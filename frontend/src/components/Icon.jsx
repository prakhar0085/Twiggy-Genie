const PATHS = {
  mic: 'M12 15a3 3 0 003-3V6a3 3 0 00-6 0v6a3 3 0 003 3zM6 11v1a6 6 0 0012 0v-1M12 18v3',
  speaker: 'M5 9h3l5-4v14l-5-4H5zM16 9a4 4 0 010 6M18.5 6.5a8 8 0 010 11',
  mute: 'M5 9h3l5-4v14l-5-4H5zM17 9l5 6M22 9l-5 6',
  send: 'M5 12h13M13 6l6 6-6 6',
  bag: 'M6 8h12l-1 12H7L6 8zm3 0V6a3 3 0 016 0v2',
  plus: 'M12 5v14M5 12h14',
  minus: 'M5 12h14',
  check: 'M5 13l4 4L19 7',
  cross: 'M6 6l12 12M18 6L6 18',
  clock: 'M12 7v5l3 2m6-2a9 9 0 11-18 0 9 9 0 0118 0z',
  pin: 'M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11zm0-8.5a2.5 2.5 0 100-5 2.5 2.5 0 000 5z',
}

export default function Icon({ name, className = 'h-4 w-4' }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={className}>
      <path d={PATHS[name]} />
    </svg>
  )
}
