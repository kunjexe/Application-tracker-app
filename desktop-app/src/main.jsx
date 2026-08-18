import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";

// Self-hosted Poppins via @fontsource - bundled into the app at build time,
// no runtime dependency on Google's font CDN. Only the weights actually
// used in styles.css are imported, to keep bundle size down.
import "@fontsource/poppins/300.css";
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "@fontsource/poppins/700.css";

import "./styles.css";

createRoot(document.getElementById("root")).render(<App />);
