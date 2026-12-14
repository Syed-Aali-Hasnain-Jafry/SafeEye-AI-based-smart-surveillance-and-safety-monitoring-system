
import { useEffect, useState } from "react";
import LoginPage from "./components/LoginPage";

const TOKEN_KEY = "safeye_access_token";

export default function AuthGate({ children }) {
  const [token, setToken] = useState(
    () => sessionStorage.getItem(TOKEN_KEY)
  );
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    if (!token) {
      setChecking(false);
      setUser(null);
      return;
    }

    const controller = new AbortController();
    setChecking(true);

    fetch("/api/auth/me", {
      headers: {
        Authorization: `Bearer ${token}`,
      },
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error("Session expired");
        }
        return response.json();
      })
      .then((data) => {
        setUser(data);
      })
      .catch((error) => {
        if (error.name === "AbortError") return;

        sessionStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setUser(null);
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setChecking(false);
        }
      });

    return () => controller.abort();
  }, [token]);

  function login(accessToken, account) {
    sessionStorage.setItem(TOKEN_KEY, accessToken);
    setToken(accessToken);
    setUser(account);
    setChecking(true);
  }

  function logout() {
    sessionStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setChecking(false);
  }

  if (checking) {
    return (
      <div style={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        background: "#0a1020",
        color: "white",
        fontFamily: "Arial, sans-serif",
      }}>
        Verifying SafEye session...
      </div>
    );
  }

  if (!token || !user) {
    return <LoginPage onLogin={login} />;
  }

  return (
    <>
      <div style={{
        position: "fixed",
        top: 12,
        right: 18,
        zIndex: 9999,
        display: "flex",
        alignItems: "center",
        gap: 12,
        padding: "8px 12px",
        borderRadius: 9,
        background: "#152641",
        color: "white",
        fontSize: 12,
        boxShadow: "0 4px 20px #0002",
      }}>
        <span>{user.email} ({user.role})</span>
        <button
          onClick={logout}
          style={{
            background: "#236fc3",
            color: "#fff",
            border: 0,
            borderRadius: 6,
            padding: "8px 12px",
            cursor: "pointer",
          }}
        >
          Logout
        </button>
      </div>

      {children}
    </>
  );
}
