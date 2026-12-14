
import { useState } from "react";
import "./LoginPage.css";

export default function LoginPage({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      if (!response.ok) {
        throw new Error("Invalid email or password.");
      }

      const data = await response.json();

      if (!data.access_token) {
        throw new Error("The server did not return an access token.");
      }

      onLogin(data.access_token, data.user);
    } catch (err) {
      setError(err.message || "Unable to sign in.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="safeye-login">
      <section className="safeye-login-hero">
        <div className="safeye-brand">
          <span className="safeye-brand-icon">◉</span>
          <span>SAFEYE</span>
        </div>

        <div className="safeye-hero-content">
          <span className="safeye-eyebrow">
            INTELLIGENT SURVEILLANCE PLATFORM
          </span>

          <h1>
            Security intelligence.
            <br />
            <span>One unified platform.</span>
          </h1>

          <p>
            Monitor surveillance footage, search tracked persons,
            investigate incidents and review AI-generated alerts
            from a centralized workspace.
          </p>

          <div className="safeye-hero-features">
            <span>Person Tracking</span>
            <span>Incident Detection</span>
            <span>Evidence Management</span>
          </div>
        </div>

        <p className="safeye-hero-footer">
          SafEye AI-Based Smart Surveillance & Safety Monitoring
        </p>
      </section>

      <section className="safeye-login-panel">
        <div className="safeye-login-form-wrapper">
          <div className="safeye-mobile-brand">◉ SAFEYE</div>

          <span className="safeye-eyebrow">
            SECURE OPERATOR ACCESS
          </span>

          <h2>Welcome back</h2>

          <p className="safeye-form-subtitle">
            Sign in to access your surveillance workspace.
          </p>

          <form onSubmit={handleSubmit}>
            <label htmlFor="safeye-email">Email address</label>
            <input
              id="safeye-email"
              type="email"
              autoComplete="username"
              placeholder="operator@example.com"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />

            <label htmlFor="safeye-password">Password</label>
            <input
              id="safeye-password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter your password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            {error && (
              <div className="safeye-login-error" role="alert">
                {error}
              </div>
            )}

            <button
              className="safeye-login-button"
              type="submit"
              disabled={loading}
            >
              {loading ? "Signing in..." : "Sign in to SafEye"}
            </button>
          </form>

          <p className="safeye-access-note">
            Authorized administrators and operators only.
          </p>
        </div>
      </section>
    </main>
  );
}
