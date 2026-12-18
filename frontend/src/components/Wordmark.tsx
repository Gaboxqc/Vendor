/** The Vendor logo: one yellow stroke, drawn from the logo file. */
export function Logo({ className = "h-7" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 668 1191"
      fill="none"
      aria-hidden="true"
      className={`w-auto text-earned ${className}`}
    >
      <path
        d="M309.378 234.678L576.72 35.0002L35.002 851.228L633.002 364.294L35.002 1156"
        stroke="currentColor"
        strokeWidth="70"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/** The name of the app, with its logo. */
export function Wordmark() {
  return (
    <span className="display flex items-center gap-2 text-xl">
      <Logo />
      Vendor
    </span>
  );
}
