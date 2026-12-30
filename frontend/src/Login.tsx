import { Overlay } from "./Overlay";
import { useCommand } from "./Desktop";
import React, { useEffect, useState } from "react";
import { Activity, UserRound, LogOut, ArrowRight } from "lucide-react";
import "./login.css";

const roles = { admin: "Administrator", operator: "Operator", view: "Anzeige" };
export type Session = {
  role: keyof typeof roles;
  name: string;
  guest?: boolean;
  remote?: boolean;
  loginPort?: number;
  setup: boolean;
  local: boolean;
};
async function call(
  path: string,
  body?: object,
  method = body ? "POST" : "GET",
) {
  const response = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const j = await response.json();
  if (!response.ok) throw Error(j.detail || "Zugriff fehlgeschlagen");
  return j;
}
function Credentials({
  action,
  done,
}: {
  action: "setup" | "login" | "users";
  done: () => void;
}) {
  const [error, fail] = useState(""),
    [busy, wait] = useState(false);
  return (
    <form
      className="credentials"
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        wait(true);
        fail("");
        try {
          await call(action, Object.fromEntries(new FormData(form)));
          form.reset();
          done();
        } catch (err) {
          fail(String(err));
        } finally {
          wait(false);
        }
      }}
    >
      <label>
        Benutzername
        <input
          autoComplete="username"
          required
          pattern="[a-zA-Z0-9._\-]{1,48}"
          title="Buchstaben ohne Umlaute, Zahlen, Punkt, Unterstrich oder Bindestrich"
          name="name"
          autoCapitalize="none"
        />
      </label>
      <label>
        Passwort
        <input
          required
          autoComplete={
            action === "login" ? "current-password" : "new-password"
          }
          name="password"
          type="password"
          minLength={12}
          maxLength={256}
          placeholder={action === "login" ? undefined : "Mindestens 12 Zeichen"}
        />
      </label>
      {action === "login" && (
        <label className="remember">
          <input type="checkbox" name="remember" value="true" />
          Angemeldet bleiben (30 Tage)
        </label>
      )}
      {action === "users" && (
        <label>
          Rolle
          <select name="role" defaultValue="view">
            {Object.entries(roles).map(([v, n]) => (
              <option key={v} value={v}>
                {n}
              </option>
            ))}
          </select>
        </label>
      )}
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
      <button disabled={busy} className="primary">
        {action === "setup"
          ? "Administrator anlegen"
          : action === "users"
            ? "Konto hinzufügen"
            : "Anmelden"}
        <ArrowRight size={17} />
      </button>
    </form>
  );
}
export function Account({
  session,
  usersPage = false,
}: {
  session: Session;
  usersPage?: boolean;
}) {
  const [users, set] = useState<Session[]>([]);
  const load = () => {
    call("users").then(set).catch(alert);
  };
  useEffect(() => {
    if (usersPage && session.role === "admin") load();
  }, [usersPage]);
  return (
    <>
      <section>
        <div className="sectionTitle">
          <h2>
            <UserRound size={20} />
            {session.name} · {roles[session.role]}
          </h2>
          {!session.guest && <button
            onClick={async () => {
              await call("logout", {});
              location.reload();
            }}
          >
            <LogOut size={18} />
            Abmelden
          </button>}
        </div>
        {usersPage && session.role === "admin" && (
          <>
            <h2>Benutzerverwaltung</h2>
            {users.map((u) => (
              <div key={u.name} className="sectionTitle">
                <span>
                  {u.name} · {roles[u.role]}
                </span>
                {u.name !== session.name && (
                  <button
                    onClick={async () => {
                      if (
                        confirm(
                          u.name + " entfernen und alle Sitzungen beenden?",
                        )
                      ) {
                        await call(
                          "users/" + encodeURIComponent(u.name),
                          undefined,
                          "DELETE",
                        );
                        load();
                      }
                    }}
                  >
                    Entfernen
                  </button>
                )}
              </div>
            ))}
          </>
        )}
      </section>
      {usersPage && session.role === "admin" && (
        <section>
          <h2>Benutzer anlegen</h2>
          <Credentials action="users" done={load} />
        </section>
      )}
    </>
  );
}
export function Login({
  children,
}: {
  children: (s: Session, login: () => void) => React.ReactNode;
}) {
  const [s, set] = useState<Session>(),
    [message, notify] = useState("Verbindung wird hergestellt …");
  const check = () => {
    call("session")
      .then(set)
      .catch(() =>
        notify("Server nicht erreichbar. Lokalen Zugriff oder HTTPS prüfen."),
      );
  };
  useEffect(() => {
    check();
  }, []);
  useCommand((action) => {
    if (action === "session" && !s?.role) check();
  });
  const [signingIn, setSigningIn] = useState(
    location.protocol === "https:" && location.hash === "#login",
  );
  useEffect(() => {
    if (location.hash === "#login") history.replaceState(null, "", location.pathname + location.search);
  }, []);
  function beginLogin() {
    if (s?.loginPort) {
      const url = new URL(location.href);
      url.protocol = "https:";
      url.port = String(s.loginPort);
      url.hash = "login";
      location.assign(url);
    } else {
      setSigningIn(true);
    }
  }
  if (s?.role) return (
    <>
      {children(s, beginLogin)}
      {s.guest && !s.loginPort && signingIn && (
        <Overlay className="guestDialog" close={() => setSigningIn(false)}>
          <section role="dialog" aria-modal="true" aria-label="Anmelden">
            <div className="row">
              <h2 className="grow">Anmelden</h2>
              <button onClick={() => setSigningIn(false)}>Abbrechen</button>
            </div>
            <Credentials action="login" done={check} />
          </section>
        </Overlay>
      )}
    </>
  );
  return (
    <div className="gate">
      <section>
        <div className="brand">
          <Activity size={32} />
          StageWatch
        </div>
        <h1>{s?.setup ? "Ersteinrichtung" : "Anmelden"}</h1>
        {!s ? (
          <>
            <p>{message}</p>
            <button onClick={check}>Erneut versuchen</button>
          </>
        ) : s.setup && !s.local ? (
          <p>
            Bitte zuerst auf dem Haupt-Mac ein Administratorkonto einrichten.
          </p>
        ) : (
          <>
            {s.setup && (
              <p>
                Lege auf diesem Mac das erste lokale Administratorkonto für
                StageWatch an.
              </p>
            )}
            <Credentials action={s.setup ? "setup" : "login"} done={check} />
          </>
        )}
      </section>
    </div>
  );
}
