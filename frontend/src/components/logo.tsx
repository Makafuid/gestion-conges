/** Logo : un calendrier aux couleurs togolaises (vert, rouge, jaune, blanc). Décoratif. */
export function Logo({ taille = 36 }: { taille?: number }) {
  return (
    <svg width={taille} height={taille} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <rect width="40" height="40" rx="10" fill="#006A4E" />
      <rect x="9" y="11" width="22" height="20" rx="3" fill="#FFFFFF" />
      <path d="M9 17V14a3 3 0 0 1 3-3h16a3 3 0 0 1 3 3v3z" fill="#D21034" />
      <rect x="14" y="8" width="2.5" height="6" rx="1.25" fill="#FFCE00" />
      <rect x="23.5" y="8" width="2.5" height="6" rx="1.25" fill="#FFCE00" />
      <path
        d="M15 24.5l3.5 3.5 7-7.5"
        stroke="#006A4E"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}