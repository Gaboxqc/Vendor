import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { ApiError, logIn } from "../api/client";
import { ME } from "../queryClient";

function problem(error: Error): string {
  if (error instanceof ApiError && error.code === "wrong_login") {
    // A locked account gets this same answer on purpose (decision 019), so it says both.
    return "El usuario o la contraseña no son correctos. Después de 10 intentos fallidos, la cuenta se bloquea 15 minutos.";
  }
  return "No se pudo contactar el servidor. Revisa tu conexión e inténtalo de nuevo.";
}

/** Login: username and password. There is no sign-up; the admin creates accounts. */
export function LoginPage() {
  const queryClient = useQueryClient();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const login = useMutation({
    mutationFn: () => logIn(username, password),
    onSuccess: (me) => queryClient.setQueryData(ME, me),
    onError: () => setPassword(""),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    login.mutate();
  }

  const field = "mt-2 block min-h-11 w-full border border-line bg-panel px-3";
  return (
    <main className="mx-auto max-w-sm px-4 py-8 sm:py-10">
      <h1 className="text-5xl font-light">Vendor</h1>
      <p className="mt-2 text-quiet">Entra con la cuenta que te dio el administrador.</p>
      <form onSubmit={submit} className="mt-8 border-t border-line pt-6">
        <label className="block">
          Usuario
          <input
            name="username"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            className={field}
          />
        </label>
        <label className="mt-4 block">
          Contraseña
          <input
            name="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className={field}
          />
        </label>
        {login.isError && (
          <p role="alert" className="mt-4">
            {problem(login.error)}
          </p>
        )}
        <button
          type="submit"
          disabled={login.isPending}
          className="mt-6 min-h-11 w-full border border-line px-5 disabled:text-quiet"
        >
          {login.isPending ? "Entrando…" : "Entrar"}
        </button>
      </form>
    </main>
  );
}
