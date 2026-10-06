export const fmtSigned = (v: number, digits = 2) => (v > 0 ? `+${v.toFixed(digits)}` : v.toFixed(digits));
