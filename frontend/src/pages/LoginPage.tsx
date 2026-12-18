import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { type FormEvent, useState } from "react";
import { ApiError, logIn } from "../api/client";
import { ME } from "../queryClient";
import { button, field, primary, title } from "../ui";

function problem(error: Error): string {
  if (error instanceof ApiError && error.code === "wrong_login") {
    // A locked account gets this same answer on purpose (decision 019), so it says both.
    return "El usuario o la contraseña no son correctos. Después de 10 intentos fallidos, la cuenta se bloquea 15 minutos.";
  }
  return "No se pudo contactar el servidor. Revisá tu conexión e intentalo de nuevo.";
}

/** Login: username and password. There is no sign-up; the admin creates accounts. */
export function LoginPage({ onBack }: { onBack?: () => void }) {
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

  return (
    <main className="mx-auto flex min-h-svh max-w-md flex-col justify-center px-4 py-10">
      {onBack && (
        <button type="button" onClick={onBack} className={`self-start gap-2 ${button}`}>
          <ArrowLeft aria-hidden="true" className="size-4" />
          Volver al inicio
        </button>
      )}
      <h1 className={`mt-8 ${title}`}>Vendor</h1>
      <p className="mt-3 text-quiet">Entrá con la cuenta que te dio el administrador.</p>
      <form
        onSubmit={submit}
        className="mt-8 rounded-panel border border-line p-6 sm:p-8"
      >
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
          className={`mt-6 w-full ${primary}`}
        >
          {login.isPending ? "Entrando…" : "Entrar"}
        </button>
      </form>
    </main>
  );
}
