/** The name of the app, with its yellow mark. */
export function Wordmark() {
  return (
    <span className="display flex items-center gap-2.5 text-xl">
      <span aria-hidden="true" className="size-3 rounded-[0.25rem] bg-earned" />
      Vendor
    </span>
  );
}
