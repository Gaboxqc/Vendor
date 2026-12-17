import { QueryCache, QueryClient } from "@tanstack/react-query";
import { isLoggedOut } from "./api/client";

export const ME = ["me"] as const;

/** Forget everything the last account saw, and show the login screen. */
export function forgetAccount(client: QueryClient): void {
  client.setQueryData(ME, null);
  client.removeQueries({ predicate: (query) => query.queryKey[0] !== ME[0] });
}

/** The app's query client. Any 401 means the session ended, so the login screen comes back. */
export function makeQueryClient(): QueryClient {
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({
      onError: (error) => {
        if (isLoggedOut(error)) forgetAccount(client);
      },
    }),
  });
  return client;
}
