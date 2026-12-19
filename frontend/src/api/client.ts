import type { components } from "./schema";

// Types come from the API's schema (decision 007). Run `python run.py types` after changing the API.
export type AccountChange = components["schemas"]["AccountChange"];
export type AccountRow = components["schemas"]["AccountRow"];
export type Accounts = components["schemas"]["Accounts"];
export type NewAccount = components["schemas"]["NewAccount"];
export type SharedSettings = components["schemas"]["SharedSettings"];
export type SettingsChange = components["schemas"]["SettingsChange"];
export type Find = components["schemas"]["Find"];
export type Finds = components["schemas"]["Finds"];
export type Me = components["schemas"]["Me"];
export type MeChange = components["schemas"]["MeChange"];
export type Listing = components["schemas"]["Listing"];
export type LocalPrice = components["schemas"]["Price"];
export type PriceCheck = components["schemas"]["PriceCheck"];
export type PriceChecks = components["schemas"]["PriceChecks"];
export type NewPrice = components["schemas"]["NewPrice"];
export type Added = components["schemas"]["Added"];
export type ProductWeight = components["schemas"]["ProductWeight"];
export type NewPurchase = components["schemas"]["NewPurchase"];
export type NewSale = components["schemas"]["NewSale"];
export type Purchase = components["schemas"]["PurchaseOut"];
export type Purchases = components["schemas"]["Purchases"];
export type SaleRow = components["schemas"]["SaleOut"];
export type Site = components["schemas"]["Site"];
export type Sources = components["schemas"]["Sources"];

export type Health = {
  status: string;
  database: "ok" | "down";
};

/** An answer from the API that was not 200. `code` comes from the error body when there is one. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** The API's address. On Vercel it is the Gabox API's own, `https://api.gabrielmayorga.dev/vendor/api/`
 * from `.env.production`, so the browser also sends the portfolio dashboard's login, which opens
 * Vendor as admin. In development and tests it is under the screens' base path, `/vendor/api/...`,
 * which Vite forwards to the API on the PC. */
export function api(path: string): string {
  const base = import.meta.env.VITE_API_URL || `${import.meta.env.BASE_URL}api/`;
  return `${base}${path}`;
}

async function request(
  method: "GET" | "POST" | "PATCH" | "DELETE",
  path: string,
  body?: unknown,
): Promise<Response> {
  // The API is on another address of the same site: send its cookies with every call.
  const init: RequestInit = { method, credentials: "include" };
  if (body !== undefined) {
    init.headers = { "Content-Type": "application/json" };
    init.body = JSON.stringify(body);
  }
  const response = await fetch(path, init);
  if (!response.ok) {
    let code = "error";
    let message = `${method} ${path} answered ${response.status}`;
    try {
      const answer = (await response.json()) as { code?: unknown; message?: unknown };
      if (typeof answer.code === "string") code = answer.code;
      if (typeof answer.message === "string") message = answer.message;
    } catch {
      // Not JSON, such as a proxy's page while the server wakes up.
    }
    throw new ApiError(response.status, code, message);
  }
  return response;
}

async function getJson<T>(path: string): Promise<T> {
  return (await (await request("GET", path)).json()) as T;
}

/** Ask the API if it is running. Throws if it does not answer with 200. */
export const getHealth = () => getJson<Health>(api("health"));
export const getFinds = () => getJson<Finds>(api("finds"));
export const getSources = () => getJson<Sources>(api("sources"));
export const getPriceChecks = () => getJson<PriceChecks>(api("price-checks"));

/** Precios: add a local price for a product. Returns the price and the rule's new answer. */
export async function addPrice(productId: number, price: NewPrice): Promise<Added> {
  return (await (await request("POST", api(`products/${productId}/prices`), price)).json()) as Added;
}

/** Correct a product's weight, in pounds from the Amazon page. It counts for every seller. */
export async function changeWeight(productId: number, weightLb: string): Promise<ProductWeight> {
  const answer = await request("PATCH", api(`products/${productId}`), { weight_lb: weightLb });
  return (await answer.json()) as ProductWeight;
}

/** Mark a match between a product and a shop item as wrong. It never comes back. */
export async function rejectMatch(productId: number, shopItemId: number): Promise<void> {
  await request("POST", api(`products/${productId}/matches/${shopItemId}/reject`));
}

/** Comprar: the Spanish text for Marketplace, with this seller's selling price. */
export const getListing = (productId: number) =>
  getJson<Listing>(api(`products/${productId}/listing`));

/** Precios: delete a price you typed. */
export async function deletePrice(priceId: number): Promise<void> {
  await request("DELETE", api(`prices/${priceId}`));
}

/** Mis compras: your own purchases, newest first, each with its sales. */
export const getPurchases = () => getJson<Purchases>(api("purchases"));

/** Record units you bought, with the price paid for each. */
export async function addPurchase(purchase: NewPurchase): Promise<Purchase> {
  return (await (await request("POST", api("purchases"), purchase)).json()) as Purchase;
}

/** Delete one of your purchases, with its sales. */
export async function deletePurchase(purchaseId: number): Promise<void> {
  await request("DELETE", api(`purchases/${purchaseId}`));
}

/** Record one unit of a purchase as sold. Returns the purchase as it is now. */
export async function addSale(purchaseId: number, sale: NewSale): Promise<Purchase> {
  return (await (await request("POST", api(`purchases/${purchaseId}/sales`), sale)).json()) as Purchase;
}

/** Delete one of your sales. The unit counts as unsold again. */
export async function deleteSale(saleId: number): Promise<void> {
  await request("DELETE", api(`sales/${saleId}`));
}

/** True when an answer means there is no live session: log in again. */
export function isLoggedOut(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

/** Who is logged in, or null when nobody is. */
export async function getMe(): Promise<Me | null> {
  try {
    return await getJson<Me>(api("me"));
  } catch (error) {
    if (isLoggedOut(error)) return null;
    throw error;
  }
}

/** Start a session. A wrong user, a wrong password and a locked account all throw `wrong_login`. */
export async function logIn(username: string, password: string): Promise<Me> {
  return (await (await request("POST", api("login"), { username, password })).json()) as Me;
}

/** Change your own money, password, or both. Returns the account as it is now. */
export async function changeMe(change: MeChange): Promise<Me> {
  return (await (await request("PATCH", api("me"), change)).json()) as Me;
}

/** Administrar, admin only: every account, by name, without its money. */
export const getAccounts = () => getJson<Accounts>(api("accounts"));

/** Administrar: create a seller with a first password. */
export async function createAccount(account: NewAccount): Promise<AccountRow> {
  return (await (await request("POST", api("accounts"), account)).json()) as AccountRow;
}

/** Administrar: reset a password, disable or enable an account. */
export async function changeAccount(id: number, change: AccountChange): Promise<AccountRow> {
  return (await (await request("PATCH", api(`accounts/${id}`), change)).json()) as AccountRow;
}

/** The shared numbers of the buying rule. Everyone reads them; only the admin changes them. */
export const getSettings = () => getJson<SharedSettings>(api("settings"));

export async function changeSettings(change: SettingsChange): Promise<SharedSettings> {
  return (await (await request("PATCH", api("settings"), change)).json()) as SharedSettings;
}

/** End this browser's session. Already logged out counts as done. */
export async function logOut(): Promise<void> {
  try {
    await request("POST", api("logout"));
  } catch (error) {
    if (!isLoggedOut(error)) throw error;
  }
}

/**
 * True when the error looks like a server that is still waking up: no answer at all, or the
 * "bad gateway", "unavailable" and "timeout" answers a sleeping Render service gives.
 */
export function isWakingUp(error: unknown): boolean {
  if (error instanceof ApiError) return [502, 503, 504].includes(error.status);
  return error instanceof TypeError; // fetch could not reach the server
}

/** About 90 seconds of retries at the usual 3-second pause: Render's wake-up time. */
const WAKE_RETRIES = 30;

/** Retry a query only while the server looks like it is waking up. */
export function retryWhileWaking(failures: number, error: unknown): boolean {
  return isWakingUp(error) && failures < WAKE_RETRIES;
}
