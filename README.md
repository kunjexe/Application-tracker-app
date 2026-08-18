# AI-Native Job Application Tracker

A job application tracker that watches your Gmail, uses Claude to detect
and classify job-application-related emails, and automatically creates and
updates tracker records — no manual data entry. Deployed on AWS using ECS
Fargate, RDS Postgres, ElastiCache Redis, and CloudFront, with Terraform
managing infrastructure and GitHub Actions handling CI/CD.

Infra pattern originally based on "Production-Ready Django Deployment on
AWS ECS & ECR," extended with a Django REST API, a Gmail OAuth + AI
classification pipeline (Celery + Claude API), and my own data model.

## Architecture

```
Gmail (OAuth2, read-only)
      |
      v
Celery Beat (hourly) --> Celery worker --> fetch new emails
                                                  |
                                                  v
                                    Claude API: classify + extract
                                    (job-related? company, role,
                                     status, confidence - Pydantic
                                     validated, never trusted raw)
                                                  |
                                                  v
                        Upsert Company / Application / InteractionLog
                                                  |
                                                  v
CloudFront (CDN, HTTPS)
      |
      v
Application Load Balancer  (public subnets)
      |
      v
ECS Fargate Service (private subnets)  <-->  ElastiCache Redis (private,
      |                                       also the Celery broker)
      v
RDS Postgres (private subnets)

Images stored in ECR. Deploys triggered by GitHub Actions on push to main.
```

## What's in this repo

- `app/core/` — Django models/API for the tracker itself (Company,
  Application, Contact, InteractionLog, Reminder)
- `app/integrations/` — the AI-native piece: Gmail OAuth, the Claude
  classification/extraction pipeline, and the Celery task that ties them
  into `core`'s models
- `desktop-app/` — Electron + React desktop client. Talks to the Django
  REST API over HTTPS; auth token stored via Electron's OS-keychain-backed
  `safeStorage`. This is the actual app you run day-to-day.
- `docker/` — production Dockerfile (multi-stage build)
- `docker-compose.yml` — local dev environment (Postgres + Redis + Django +
  Celery worker + Celery beat)
- `terraform/` — all AWS infrastructure as modules (vpc, rds, elasticache,
  ecr, alb, ecs, cloudfront)
- `.github/workflows/deploy.yml` — CI/CD: test, build, push to ECR, deploy to ECS

## Running the desktop app

The desktop app is a thin client — it needs the Django API running
somewhere it can reach (locally via docker-compose, or your deployed
CloudFront domain).

```bash
cd desktop-app
npm install
npm run dev        # opens the Electron window pointed at Vite's dev server
```

On first launch: enter the API server URL (`http://localhost:8000` for
local dev, or your CloudFront domain in production) and log in with the
Django superuser you created earlier. "Connect Gmail" opens your system
browser to complete the OAuth flow server-side — the desktop app itself
never sees your Gmail credentials.

To build distributable installers (`.dmg`/`.exe`/`.AppImage`):
```bash
npm run dist
```

## Setting up Gmail + Claude (required for the AI sync feature)

1. **Google Cloud OAuth credentials**: create a project at
   [console.cloud.google.com](https://console.cloud.google.com/apis/credentials),
   create an OAuth 2.0 Client ID (type: Web application), add
   `http://localhost:8000/gmail/callback/` as an authorized redirect URI.
   Put the client ID/secret in `.env` as `GOOGLE_OAUTH_CLIENT_ID` /
   `GOOGLE_OAUTH_CLIENT_SECRET`.
2. **Claude API key**: get one from
   [console.anthropic.com](https://console.anthropic.com/), put it in
   `.env` as `ANTHROPIC_API_KEY`.
3. **Connect your account**: log in at `/admin/`, then visit
   `/gmail/connect/` to go through the OAuth consent flow (read-only
   scope — this app never sends email or modifies your mailbox).
4. **Trigger a sync manually** (instead of waiting for the hourly job):
   ```bash
   docker compose exec web python manage.py sync_gmail
   ```
5. Check `/admin/integrations/processedemail/` to see what the AI
   classified — including emails it decided were *not* job-related, and
   its confidence/reasoning for each decision. This is the single most
   useful screen for debugging or demoing the AI pipeline.

## Phase 1–2: Run locally (no AWS needed)

```bash
cp .env.example .env
docker compose up --build
```

Then in another terminal, create a superuser to access `/admin/`:

```bash
docker compose exec web python manage.py createsuperuser
```

Visit:
- `http://localhost:8000/admin/` — Django admin
- `http://localhost:8000/api/applications/` — REST API
- `http://localhost:8000/healthz/` — health check endpoint (used by the ALB later)

## Phase 3–8: Deploy to AWS (once your AWS account is ready)

1. **Install prerequisites**: AWS CLI, Terraform >= 1.5, Docker.
2. **Configure AWS credentials**: `aws configure`
3. **Set up Terraform variables**:
   ```bash
   cd terraform
   cp terraform.tfvars.example terraform.tfvars
   # edit terraform.tfvars with real values
   ```
4. **Provision infrastructure**:
   ```bash
   terraform init
   terraform plan
   terraform apply
   ```
5. **Build and push the first image manually** (CI/CD handles this afterward):
   ```bash
   aws ecr get-login-password --region us-east-1 | \
     docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

   docker build -f docker/Dockerfile -t job-tracker .
   docker tag job-tracker:latest <ecr-repo-url>:latest
   docker push <ecr-repo-url>:latest
   ```
6. **Force a new deployment** so ECS picks up the image:
   ```bash
   aws ecs update-service --cluster job-tracker-cluster \
     --service job-tracker-service --force-new-deployment
   ```
7. **Run migrations** against RDS — easiest via `aws ecs execute-command` into
   a running task, or a one-off ECS task using the same image with
   `python manage.py migrate` as the command.
8. **Set up GitHub Actions secrets** (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
   so future pushes to `main` auto-deploy via `.github/workflows/deploy.yml`.
9. **Visit your CloudFront domain** — from `terraform output cloudfront_domain`.

## Failure modes and how they're handled

- **AI extraction never trusted raw**: the Claude response is parsed into a
  Pydantic schema; a malformed response is treated as "not job related"
  instead of crashing the sync run or writing garbage into the database.
- **Confidence threshold**: emails classified below `MIN_CONFIDENCE_TO_ACT`
  (0.6) are logged in `ProcessedEmail` for visibility but don't create or
  modify an `Application` — a wrong auto-match is worse than a missed one.
- **Dedup ledger**: every processed `gmail_message_id` is recorded, so
  re-running a sync (or an hourly overlap) never double-processes an email
  or double-bills the Claude API for it.
- **Per-account isolation**: one account's Gmail API error or AI failure
  is caught and logged without blocking sync for other accounts.
- **ALB health checks** hit `/healthz/` — unhealthy tasks are automatically
  replaced by ECS.
- **DB/Redis credentials** are stored in Secrets Manager, not baked into the
  image or committed to git.
- **CI runs tests before deploying** — a failing test blocks the ECR push
  and ECS deploy entirely.
- **Terraform `lifecycle { ignore_changes = [task_definition] }`** on the ECS
  service prevents Terraform from reverting the image tag that CI/CD deploys.
- **Known gaps (intentional, for now)**:
  - CloudFront talks to the ALB over HTTP, not HTTPS — no ACM
    certificate/custom domain yet.
  - Celery worker/beat run locally via docker-compose but aren't yet
    provisioned as ECS services in Terraform — see roadmap.
  - The packaged desktop app loads over `file://`, which CORS can't cleanly
    allowlist — see the note in `settings.py` near `CORS_ALLOW_ALL_ORIGINS`.
    Fine for a portfolio demo; a production version would route packaged-app
    traffic through a small local proxy or a custom `app://` protocol instead.

## Roadmap

- [x] Local Django app with Postgres + Redis
- [x] Dockerized for production
- [x] Terraform: VPC, RDS, ElastiCache, ECR, ALB, ECS, CloudFront
- [x] CI/CD via GitHub Actions
- [x] Gmail OAuth + Claude-powered classification/extraction pipeline
- [x] Celery + Celery Beat for hourly sync (local dev)
- [x] Electron + React desktop client (token auth, Gmail connect via system browser)
- [ ] Terraform: ECS services for Celery worker + beat (production)
- [ ] Custom domain + ACM cert (HTTPS end-to-end)
- [ ] Eval set: a fixed batch of sample emails with known-correct
      classifications, run in CI to catch prompt/model regressions
