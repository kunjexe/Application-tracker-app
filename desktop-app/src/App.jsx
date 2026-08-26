import React, { useEffect, useState } from "react";
import Login from "./components/Login.jsx";
import Dashboard from "./components/Dashboard.jsx";

export default function App() {
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [loggedIn, setLoggedIn] = useState(false);
  const [apiBaseUrl, setApiBaseUrl] = useState("");

  useEffect(() => {
    (async () => {
      const token = await window.desktop.getToken();
      const url = await window.desktop.getApiBaseUrl();
      setApiBaseUrl(url);
      setLoggedIn(Boolean(token));
      setCheckingAuth(false);
    })();
  }, []);

  if (checkingAuth) return null;

  return loggedIn ? (
    <Dashboard apiBaseUrl={apiBaseUrl} onLoggedOut={() => setLoggedIn(false)} />
  ) : (
    <Login
      onLoggedIn={async () => {
        setApiBaseUrl(await window.desktop.getApiBaseUrl());
        setLoggedIn(true);
      }}
    />
  );
}
