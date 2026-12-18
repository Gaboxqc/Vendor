/**
 * The shared look of the screens ("Screens" in design.md), so every page uses the same buttons,
 * fields and widths. Rounded corners come from index.css.
 */

/** A page of the app. Wide screens get more room. */
export const page = "mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 sm:py-12 lg:px-8";

/** The big title at the top of a page. */
export const title = "display text-4xl sm:text-5xl";

/** A smaller heading inside a page. */
export const subtitle = "display text-2xl";

/** A quiet button: outline only. */
export const button =
  "inline-flex min-h-11 items-center justify-center rounded-control border border-line px-5 transition-colors hover:border-quiet hover:bg-panel disabled:text-quiet disabled:hover:bg-transparent";

/** The one main action on a form: solid yellow. */
export const primary =
  "inline-flex min-h-11 items-center justify-center rounded-control bg-earned px-5 font-semibold text-on-earned transition-opacity hover:opacity-90 disabled:opacity-60";

/** A text field. */
export const field =
  "mt-2 block min-h-11 w-full border border-line bg-panel px-3 transition-colors hover:border-quiet focus:border-earned";
