// ============================================================
// Configuration des couleurs (codes ANSI)
// Modifier ces valeurs pour changer les couleurs du banner
// ============================================================
const COLORS = {
  title:    '\x1b[38;5;213m', // violet clair  — le grand titre ASCII
  accent:   '\x1b[38;5;87m',  // cyan clair    — les bordures/décorations
  subtitle: '\x1b[38;5;220m', // jaune doré    — "made by ..."
  reset:    '\x1b[0m',
  bold:     '\x1b[1m',
};

const C = COLORS;

const banner = `
${C.accent}${C.bold}╔══════════════════════════════════════════════════════════════╗${C.reset}
${C.accent}${C.bold}║${C.reset}                                                              ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}███╗   ███╗███████╗██████╗ ██╗ █████╗ ${C.reset}                      ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}████╗ ████║██╔════╝██╔══██╗██║██╔══██╗${C.reset}                      ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}██╔████╔██║█████╗  ██║  ██║██║███████║${C.reset}                      ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}██║╚██╔╝██║██╔══╝  ██║  ██║██║██╔══██║${C.reset}                      ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}██║ ╚═╝ ██║███████╗██████╔╝██║██║  ██║${C.reset}                      ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}╚═╝     ╚═╝╚══════╝╚═════╝ ╚═╝╚═╝  ╚═╝${C.reset}                      ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}                                                              ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}████████╗██████╗  █████╗  ██████╗██╗  ██╗███████╗██████╗ ${C.reset}   ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}╚══██╔══╝██╔══██╗██╔══██╗██╔════╝██║ ██╔╝██╔════╝██╔══██╗${C.reset}   ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}   ██║   ██████╔╝███████║██║     █████╔╝ █████╗  ██████╔╝${C.reset}   ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}   ██║   ██╔══██╗██╔══██║██║     ██╔═██╗ ██╔══╝  ██╔══██╗${C.reset}   ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}   ██║   ██║  ██║██║  ██║╚██████╗██║  ██╗███████╗██║  ██║${C.reset}   ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}  ${C.title}${C.bold}   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝${C.reset}   ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}                                                              ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}              ${C.subtitle}${C.bold}✦  made by Freminet Baptiste  ✦${C.reset}                 ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}║${C.reset}                                                              ${C.accent}${C.bold}║${C.reset}
${C.accent}${C.bold}╚══════════════════════════════════════════════════════════════╝${C.reset}
`;

process.stdout.write(banner);
