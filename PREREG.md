# Written 2026-12-23 before any package was downloaded
Question: of the services Debian 13 (main, amd64+all) ships with Restart=always or on-failure, how many can systemd's start limit never stop, even
when the process dies instantly?
Rule: never = limit disabled (interval or burst 0) or burst*RestartSec >= interval. Defaults 100ms, 5 starts, 10 s.
Give-up time for an instant crash = burst*RestartSec. Headroom = interval/burst - RestartSec (longest run before the crash that still trips it).
Guess: 35% never (range 25-50); more than half of the rest give up in about half a second.
Primary unit: service file. Sensitivity: one vote per source package. Check: systemd itself must read the same three values as my parser.
Limits: Debian's shipped files only; drop-ins and admin edits not seen; shipping is not running.
