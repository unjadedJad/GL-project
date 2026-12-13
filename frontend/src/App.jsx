import { useEffect, useState } from "react";

import { apiFetch } from "./services/api.js";

export default function App() {
  const [status, setStatus] = useState("loading");
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    // Cold start Render : message d'attente si la 1re requête dépasse 3 s
    const timer = setTimeout(() => setSlow(true), 3000);
    apiFetch("/health")
      .then(() => setStatus("ok"))
      .catch(() => setStatus("error"))
      .finally(() => clearTimeout(timer));
    return () => clearTimeout(timer);
  }, []);

  return (
    <main className="mx-auto flex min-h-screen max-w-xl flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-3xl font-bold">QuizArena</h1>
      {status === "loading" && (
        <p className="text-gray-600">
          {slow
            ? "Le serveur se réveille, cela peut prendre jusqu'à 30 secondes…"
            : "Chargement…"}
        </p>
      )}
      {status === "error" && (
        <p className="text-red-600">
          Serveur injoignable. Réessayez plus tard.
        </p>
      )}
      {status === "ok" && <p className="text-green-700">API connectée.</p>}
    </main>
  );
}
