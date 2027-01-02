### Livebox Monitor SVG icons module ###

# Icons from the Lucide project - https://lucide.dev - v0.468.0
#
# ISC License
#
# Copyright (c) for portions of Lucide are held by Cole Bemis 2013-2022 as part of Feather (MIT). All other copyright (c) for Lucide are held by Lucide Contributors 2022.
#
# Permission to use, copy, modify, and/or distribute this software for any
# purpose with or without fee is hereby granted, provided that the above
# copyright notice and this permission notice appear in all copies.
#
# THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
# WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
# MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
# ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
# WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
# ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
# OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.


# ################################ VARS & DEFS ################################

# SVG document template - icons are drawn on a 24x24 grid
SVG_TEMPLATE = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" '
                'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')

# SVG icons body by Lucide name
SVG_ICONS = {
    "activity":
        '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "airplay":
        '<path d="M5 17H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-1"/>'
        '<path d="m12 15 5 6H7Z"/>',
    "apple":
        '<path d="M12 20.94c1.5 0 2.75 1.06 4 1.06 3 0 6-8 6-12.22A4.91 4.91 0 0 0 17 5c-2.22 0-4 1.44-5 2-1-.56-2.78-2-5-2a4.9 4.9 0 0 0-5 4.78C2 14 5 22 8 22c1.25 0 2.5-1.06 4-1.06Z"/>'
        '<path d="M10 2c1 .5 2 2 2 5"/>',
    "audio-lines":
        '<path d="M2 10v3"/>'
        '<path d="M6 6v11"/>'
        '<path d="M10 3v18"/>'
        '<path d="M14 8v7"/>'
        '<path d="M18 5v13"/>'
        '<path d="M22 10v3"/>',
    "ban":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="m4.9 4.9 14.2 14.2"/>',
    "bell":
        '<path d="M10.268 21a2 2 0 0 0 3.464 0"/>'
        '<path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    "blinds":
        '<path d="M3 3h18"/>'
        '<path d="M20 7H8"/>'
        '<path d="M20 11H8"/>'
        '<path d="M10 19h10"/>'
        '<path d="M8 15h12"/>'
        '<path d="M4 3v14"/>'
        '<circle cx="4" cy="19" r="2"/>',
    "blocks":
        '<rect width="7" height="7" x="14" y="3" rx="1"/>'
        '<path d="M10 21V8a1 1 0 0 0-1-1H4a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-5a1 1 0 0 0-1-1H3"/>',
    "bot":
        '<path d="M12 8V4H8"/>'
        '<rect width="16" height="12" x="4" y="8" rx="2"/>'
        '<path d="M2 14h2"/>'
        '<path d="M20 14h2"/>'
        '<path d="M15 13v2"/>'
        '<path d="M9 13v2"/>',
    "box":
        '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/>'
        '<path d="m3.3 7 8.7 5 8.7-5"/>'
        '<path d="M12 22V12"/>',
    "bug":
        '<path d="m8 2 1.88 1.88"/>'
        '<path d="M14.12 3.88 16 2"/>'
        '<path d="M9 7.13v-1a3.003 3.003 0 1 1 6 0v1"/>'
        '<path d="M12 20c-3.3 0-6-2.7-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3c0 3.3-2.7 6-6 6"/>'
        '<path d="M12 20v-9"/>'
        '<path d="M6.53 9C4.6 8.8 3 7.1 3 5"/>'
        '<path d="M6 13H2"/>'
        '<path d="M3 21c0-2.1 1.7-3.9 3.8-4"/>'
        '<path d="M20.97 5c0 2.1-1.6 3.8-3.5 4"/>'
        '<path d="M22 13h-4"/>'
        '<path d="M17.2 17c2.1.1 3.8 1.9 3.8 4"/>',
    "calendar-clock":
        '<path d="M21 7.5V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h3.5"/>'
        '<path d="M16 2v4"/>'
        '<path d="M8 2v4"/>'
        '<path d="M3 10h5"/>'
        '<path d="M17.5 17.5 16 16.3V14"/>'
        '<circle cx="16" cy="16" r="6"/>',
    "cast":
        '<path d="M2 8V6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-6"/>'
        '<path d="M2 12a9 9 0 0 1 8 8"/>'
        '<path d="M2 16a5 5 0 0 1 4 4"/>'
        '<line x1="2" x2="2.01" y1="20" y2="20"/>',
    "cctv":
        '<path d="M16.75 12h3.632a1 1 0 0 1 .894 1.447l-2.034 4.069a1 1 0 0 1-1.708.134l-2.124-2.97"/>'
        '<path d="M17.106 9.053a1 1 0 0 1 .447 1.341l-3.106 6.211a1 1 0 0 1-1.342.447L3.61 12.3a2.92 2.92 0 0 1-1.3-3.91L3.69 5.6a2.92 2.92 0 0 1 3.92-1.3z"/>'
        '<path d="M2 19h3.76a2 2 0 0 0 1.8-1.1L9 15"/>'
        '<path d="M2 21v-4"/>'
        '<path d="M7 9h.01"/>',
    "chart-line":
        '<path d="M3 3v16a2 2 0 0 0 2 2h16"/>'
        '<path d="m19 9-5 5-4-4-3 3"/>',
    "check":
        '<path d="M20 6 9 17l-5-5"/>',
    "chevron-down":
        '<path d="m6 9 6 6 6-6"/>',
    "chevron-up":
        '<path d="m18 15-6-6-6 6"/>',
    "circle-check":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="m9 12 2 2 4-4"/>',
    "circle-gauge":
        '<path d="M15.6 2.7a10 10 0 1 0 5.7 5.7"/>'
        '<circle cx="12" cy="12" r="2"/>'
        '<path d="M13.4 10.6 19 5"/>',
    "circle-help":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
        '<path d="M12 17h.01"/>',
    "circle-minus":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M8 12h8"/>',
    "circle-plus":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M8 12h8"/>'
        '<path d="M12 8v8"/>',
    "circle-x":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="m15 9-6 6"/>'
        '<path d="m9 9 6 6"/>',
    "door-open":
        '<path d="M13 4h3a2 2 0 0 1 2 2v14"/>'
        '<path d="M2 20h3"/>'
        '<path d="M13 20h9"/>'
        '<path d="M10 12v.01"/>'
        '<path d="M13 4.562v16.157a1 1 0 0 1-1.242.97L5 20V5.562a2 2 0 0 1 1.515-1.94l4-1A2 2 0 0 1 13 4.561Z"/>',
    "download":
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="7 10 12 15 17 10"/>'
        '<line x1="12" x2="12" y1="15" y2="3"/>',
    "eye":
        '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/>'
        '<circle cx="12" cy="12" r="3"/>',
    "file-text":
        '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
        '<path d="M14 2v4a2 2 0 0 0 2 2h4"/>'
        '<path d="M10 9H8"/>'
        '<path d="M16 13H8"/>'
        '<path d="M16 17H8"/>',
    "gamepad-2":
        '<line x1="6" x2="10" y1="11" y2="11"/>'
        '<line x1="8" x2="8" y1="9" y2="13"/>'
        '<line x1="15" x2="15.01" y1="12" y2="12"/>'
        '<line x1="18" x2="18.01" y1="10" y2="10"/>'
        '<path d="M17.32 5H6.68a4 4 0 0 0-3.978 3.59c-.006.052-.01.101-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258-.007-.05-.011-.1-.017-.151A4 4 0 0 0 17.32 5z"/>',
    "gauge":
        '<path d="m12 14 4-4"/>'
        '<path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "globe":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/>'
        '<path d="M2 12h20"/>',
    "hard-drive":
        '<line x1="22" x2="2" y1="12" y2="12"/>'
        '<path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>'
        '<line x1="6" x2="6.01" y1="16" y2="16"/>'
        '<line x1="10" x2="10.01" y1="16" y2="16"/>',
    "history":
        '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
        '<path d="M3 3v5h5"/>'
        '<path d="M12 7v5l4 2"/>',
    "house":
        '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/>'
        '<path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "info":
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M12 16v-4"/>'
        '<path d="M12 8h.01"/>',
    "key-round":
        '<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z"/>'
        '<circle cx="16.5" cy="7.5" r=".5" fill="currentColor"/>',
    "laptop":
        '<path d="M20 16V7a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v9m16 0H4m16 0 1.28 2.55a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45L4 16"/>',
    "layout-dashboard":
        '<rect width="7" height="9" x="3" y="3" rx="1"/>'
        '<rect width="7" height="5" x="14" y="3" rx="1"/>'
        '<rect width="7" height="9" x="14" y="12" rx="1"/>'
        '<rect width="7" height="5" x="3" y="16" rx="1"/>',
    "layout-grid":
        '<rect width="7" height="7" x="3" y="3" rx="1"/>'
        '<rect width="7" height="7" x="14" y="3" rx="1"/>'
        '<rect width="7" height="7" x="14" y="14" rx="1"/>'
        '<rect width="7" height="7" x="3" y="14" rx="1"/>',
    "library":
        '<path d="m16 6 4 14"/>'
        '<path d="M12 6v14"/>'
        '<path d="M8 8v12"/>'
        '<path d="M4 4v16"/>',
    "lightbulb":
        '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/>'
        '<path d="M9 18h6"/>'
        '<path d="M10 22h4"/>',
    "list":
        '<path d="M3 12h.01"/>'
        '<path d="M3 18h.01"/>'
        '<path d="M3 6h.01"/>'
        '<path d="M8 12h13"/>'
        '<path d="M8 18h13"/>'
        '<path d="M8 6h13"/>',
    "list-x":
        '<path d="M11 12H3"/>'
        '<path d="M16 6H3"/>'
        '<path d="M16 18H3"/>'
        '<path d="m19 10-4 4"/>'
        '<path d="m15 10 4 4"/>',
    "log-out":
        '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>'
        '<polyline points="16 17 21 12 16 7"/>'
        '<line x1="21" x2="9" y1="12" y2="12"/>',
    "mail":
        '<rect width="20" height="16" x="2" y="4" rx="2"/>'
        '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "monitor":
        '<rect width="20" height="14" x="2" y="3" rx="2"/>'
        '<line x1="8" x2="16" y1="21" y2="21"/>'
        '<line x1="12" x2="12" y1="17" y2="21"/>',
    "virtual-machine":
        '<path d="M6 7V5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2"/>'
        '<rect x="2" y="7" width="16" height="12" rx="2"/>'
        '<path d="M7 22h6m-3-3v3"/>',
    "network":
        '<rect x="16" y="16" width="6" height="6" rx="1"/>'
        '<rect x="2" y="16" width="6" height="6" rx="1"/>'
        '<rect x="9" y="2" width="6" height="6" rx="1"/>'
        '<path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/>'
        '<path d="M12 12V8"/>',
    "panel-left-close":
        '<rect width="18" height="18" x="3" y="3" rx="2"/>'
        '<path d="M9 3v18"/>'
        '<path d="m16 15-3-3 3-3"/>',
    "panel-left-open":
        '<rect width="18" height="18" x="3" y="3" rx="2"/>'
        '<path d="M9 3v18"/>'
        '<path d="m14 9 3 3-3 3"/>',
    "pencil":
        '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/>'
        '<path d="m15 5 4 4"/>',
    "phone":
        '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "phone-call":
        '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>'
        '<path d="M14.05 2a9 9 0 0 1 8 7.94"/>'
        '<path d="M14.05 6A5 5 0 0 1 18 10"/>',
    "phone-incoming":
        '<polyline points="16 2 16 8 22 8"/>'
        '<line x1="22" x2="16" y1="2" y2="8"/>'
        '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "phone-missed":
        '<line x1="22" x2="16" y1="2" y2="8"/>'
        '<line x1="16" x2="22" y1="2" y2="8"/>'
        '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "phone-off":
        '<path d="M10.68 13.31a16 16 0 0 0 3.41 2.6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7 2 2 0 0 1 1.72 2v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.42 19.42 0 0 1-3.33-2.67m-2.67-3.34a19.79 19.79 0 0 1-3.07-8.63A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91"/>'
        '<line x1="22" x2="2" y1="2" y2="22"/>',
    "phone-outgoing":
        '<polyline points="22 8 22 2 16 2"/>'
        '<line x1="16" x2="22" y1="8" y2="2"/>'
        '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "plug":
        '<path d="M12 22v-5"/>'
        '<path d="M9 8V2"/>'
        '<path d="M15 8V2"/>'
        '<path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',
    "plug-zap":
        '<path d="M6.3 20.3a2.4 2.4 0 0 0 3.4 0L12 18l-6-6-2.3 2.3a2.4 2.4 0 0 0 0 3.4Z"/>'
        '<path d="m2 22 3-3"/>'
        '<path d="M7.5 13.5 10 11"/>'
        '<path d="M10.5 16.5 13 14"/>'
        '<path d="m18 3-4 4h6l-4 4"/>',
    "plus":
        '<path d="M5 12h14"/>'
        '<path d="M12 5v14"/>',
    "power":
        '<path d="M12 2v10"/>'
        '<path d="M18.4 6.6a9 9 0 1 1-12.77.04"/>',
    "printer":
        '<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/>'
        '<path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6"/>'
        '<rect x="6" y="14" width="12" height="8" rx="1"/>',
    "radar":
        '<path d="M19.07 4.93A10 10 0 0 0 6.99 3.34"/>'
        '<path d="M4 6h.01"/>'
        '<path d="M2.29 9.62A10 10 0 1 0 21.31 8.35"/>'
        '<path d="M16.24 7.76A6 6 0 1 0 8.23 16.67"/>'
        '<path d="M12 18h.01"/>'
        '<path d="M17.99 11.66A6 6 0 0 1 15.77 16.67"/>'
        '<circle cx="12" cy="12" r="2"/>'
        '<path d="m13.41 10.59 5.66-5.66"/>',
    "radio":
        '<path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9"/>'
        '<path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5"/>'
        '<circle cx="12" cy="12" r="2"/>'
        '<path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5"/>'
        '<path d="M19.1 4.9C23 8.8 23 15.1 19.1 19"/>',
    "radio-tower":
        '<path d="M4.9 16.1C1 12.2 1 5.8 4.9 1.9"/>'
        '<path d="M7.8 4.7a6.14 6.14 0 0 0-.8 7.5"/>'
        '<circle cx="12" cy="9" r="2"/>'
        '<path d="M16.2 4.8c2 2 2.26 5.11.8 7.47"/>'
        '<path d="M19.1 1.9a9.96 9.96 0 0 1 0 14.1"/>'
        '<path d="M9.5 18h5"/>'
        '<path d="m8 22 4-11 4 11"/>',
    "refresh-cw":
        '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/>'
        '<path d="M21 3v5h-5"/>'
        '<path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/>'
        '<path d="M8 16H3v5"/>',
    "rotate-ccw":
        '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
        '<path d="M3 3v5h5"/>',
    "route":
        '<circle cx="6" cy="19" r="3"/>'
        '<path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/>'
        '<circle cx="18" cy="5" r="3"/>',
    "router":
        '<rect width="20" height="8" x="2" y="14" rx="2"/>'
        '<path d="M6.01 18H6"/>'
        '<path d="M10.01 18H10"/>'
        '<path d="M15 10v4"/>'
        '<path d="M17.84 7.17a4 4 0 0 0-5.66 0"/>'
        '<path d="M20.66 4.34a8 8 0 0 0-11.31 0"/>',
    "search":
        '<circle cx="11" cy="11" r="8"/>'
        '<path d="m21 21-4.3-4.3"/>',
    "server":
        '<rect width="20" height="8" x="2" y="2" rx="2" ry="2"/>'
        '<rect width="20" height="8" x="2" y="14" rx="2" ry="2"/>'
        '<line x1="6" x2="6.01" y1="6" y2="6"/>'
        '<line x1="6" x2="6.01" y1="18" y2="18"/>',
    "settings":
        '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/>'
        '<circle cx="12" cy="12" r="3"/>',
    "shield":
        '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
    "shuffle":
        '<path d="m18 14 4 4-4 4"/>'
        '<path d="m18 2 4 4-4 4"/>'
        '<path d="M2 18h1.973a4 4 0 0 0 3.3-1.7l5.454-8.6a4 4 0 0 1 3.3-1.7H22"/>'
        '<path d="M2 6h1.972a4 4 0 0 1 3.6 2.2"/>'
        '<path d="M22 18h-6.041a4 4 0 0 1-3.3-1.8l-.359-.45"/>',
    "signal":
        '<path d="M2 20h.01"/>'
        '<path d="M7 20v-4"/>'
        '<path d="M12 20v-8"/>'
        '<path d="M17 20V8"/>'
        '<path d="M22 4v16"/>',
    "siren":
        '<path d="M7 18v-6a5 5 0 1 1 10 0v6"/>'
        '<path d="M5 21a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-1a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2z"/>'
        '<path d="M21 12h1"/>'
        '<path d="M18.5 4.5 18 5"/>'
        '<path d="M2 12h1"/>'
        '<path d="M12 2v1"/>'
        '<path d="m4.929 4.929.707.707"/>'
        '<path d="M12 12v6"/>',
    "smartphone":
        '<rect width="14" height="20" x="5" y="2" rx="2" ry="2"/>'
        '<path d="M12 18h.01"/>',
    "speaker":
        '<rect width="16" height="20" x="4" y="2" rx="2"/>'
        '<path d="M12 6h.01"/>'
        '<circle cx="12" cy="14" r="4"/>'
        '<path d="M12 14h.01"/>',
    "sun":
        '<circle cx="12" cy="12" r="4"/>'
        '<path d="M12 2v2"/>'
        '<path d="M12 20v2"/>'
        '<path d="m4.93 4.93 1.41 1.41"/>'
        '<path d="m17.66 17.66 1.41 1.41"/>'
        '<path d="M2 12h2"/>'
        '<path d="M20 12h2"/>'
        '<path d="m6.34 17.66-1.41 1.41"/>'
        '<path d="m19.07 4.93-1.41 1.41"/>',
    "tablet":
        '<rect width="16" height="20" x="4" y="2" rx="2" ry="2"/>'
        '<line x1="12" x2="12.01" y1="18" y2="18"/>',
    "tag":
        '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/>'
        '<circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/>',
    "terminal":
        '<polyline points="4 17 10 11 4 5"/>'
        '<line x1="12" x2="20" y1="19" y2="19"/>',
    "toggle-right":
        '<rect width="20" height="12" x="2" y="6" rx="6" ry="6"/>'
        '<circle cx="16" cy="12" r="2"/>',
    "trash-2":
        '<path d="M3 6h18"/>'
        '<path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>'
        '<path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>'
        '<line x1="10" x2="10" y1="11" y2="17"/>'
        '<line x1="14" x2="14" y1="11" y2="17"/>',
    "tv":
        '<rect width="20" height="15" x="2" y="7" rx="2" ry="2"/>'
        '<polyline points="17 2 12 7 7 2"/>',
    "tv-minimal-play":
        '<path d="M10 7.75a.75.75 0 0 1 1.142-.638l3.664 2.249a.75.75 0 0 1 0 1.278l-3.664 2.25a.75.75 0 0 1-1.142-.64z"/>'
        '<path d="M7 21h10"/>'
        '<rect width="20" height="14" x="2" y="3" rx="2"/>',
    "unlink":
        '<path d="m18.84 12.25 1.72-1.71h-.02a5.004 5.004 0 0 0-.12-7.07 5.006 5.006 0 0 0-6.95 0l-1.72 1.71"/>'
        '<path d="m5.17 11.75-1.71 1.71a5.004 5.004 0 0 0 .12 7.07 5.006 5.006 0 0 0 6.95 0l1.71-1.71"/>'
        '<line x1="8" x2="8" y1="2" y2="5"/>'
        '<line x1="2" x2="5" y1="8" y2="8"/>'
        '<line x1="16" x2="16" y1="19" y2="22"/>'
        '<line x1="19" x2="22" y1="16" y2="16"/>',
    "upload":
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="17 8 12 3 7 8"/>'
        '<line x1="12" x2="12" y1="3" y2="15"/>',
    "usb":
        '<circle cx="10" cy="7" r="1"/>'
        '<circle cx="4" cy="20" r="1"/>'
        '<path d="M4.7 19.3 19 5"/>'
        '<path d="m21 3-3 1 2 2Z"/>'
        '<path d="M9.26 7.68 5 12l2 5"/>'
        '<path d="m10 14 5 2 3.5-3.5"/>'
        '<path d="m18 12 1-1 1 1-1 1Z"/>',
    "user":
        '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>'
        '<circle cx="12" cy="7" r="4"/>',
    "users":
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
        '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "waypoints":
        '<circle cx="12" cy="4.5" r="2.5"/>'
        '<path d="m10.2 6.3-3.9 3.9"/>'
        '<circle cx="4.5" cy="12" r="2.5"/>'
        '<path d="M7 12h10"/>'
        '<circle cx="19.5" cy="12" r="2.5"/>'
        '<path d="m13.8 17.7 3.9-3.9"/>'
        '<circle cx="12" cy="19.5" r="2.5"/>',
    "wifi":
        '<path d="M12 20h.01"/>'
        '<path d="M2 8.82a15 15 0 0 1 20 0"/>'
        '<path d="M5 12.859a10 10 0 0 1 14 0"/>'
        '<path d="M8.5 16.429a5 5 0 0 1 7 0"/>',
    "wifi-off":
        '<path d="M12 20h.01"/>'
        '<path d="M8.5 16.429a5 5 0 0 1 7 0"/>'
        '<path d="M5 12.859a10 10 0 0 1 5.17-2.69"/>'
        '<path d="M19 12.859a10 10 0 0 0-2.007-1.523"/>'
        '<path d="M2 8.82a15 15 0 0 1 4.177-2.643"/>'
        '<path d="M22 8.82a15 15 0 0 0-11.288-3.764"/>'
        '<path d="m2 2 20 20"/>',
    "x":
        '<path d="M18 6 6 18"/>'
        '<path d="m6 6 12 12"/>',
    "zap":
        '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>'
}

# SVG icon for each device type by Livebox key - can be a tuple with an OS mark to add on the icon
DEVICE_SVG_ICONS = {
    "Unknown": "circle-help",
    "AC Outlet": "plug",
    "Acces Point": "router",
    "Airbox": "radio-tower",
    "Apple AirPort": "router",
    "Apple AirPort Time Capsule": "hard-drive",
    "Apple Time Capsule": "hard-drive",
    "Apple TV": "airplay",
    "Chromecast": "cast",
    "Desktop": "monitor",
    "Desktop Linux": ("monitor", "terminal"),
    "Desktop iOS": ("monitor", "apple"),
    "Desktop Windows": ("monitor", "layout-grid"),
    "Game Console": "gamepad-2",
    "Dimmable Color Bulb": "sun",
    "Djingo Speaker": "audio-lines",
    "Domestic Robot": "bot",
    "Domino": "blocks",
    "Door Sensor": "door-open",
    "ExtenderTV": "plug-zap",
    "ExtenderWiFiPlus": "router",
    "Femtocell": "radio-tower",
    "Google OnHub": "router",
    "HiFi": "speaker",
    "HomeLibrary": "library",
    "HomeLive": "house",
    "Homepoint": "house",
    "IP Camera": "cctv",
    "Laptop": "laptop",
    "Laptop iOS": ("laptop", "apple"),
    "Laptop Linux": ("laptop", "terminal"),
    "Laptop Windows": ("laptop", "layout-grid"),
    "leBloc": "box",
    "HomePlug": "plug-zap",
    "LivePlugWifi": "plug-zap",
    "WiFiExtender": "wifi",
    "Liveradio": "radio",
    "Motion Sensor": "radar",
    "Nas": "server",
    "Notebook": "laptop",
    "Notebook Linux": ("laptop", "terminal"),
    "Notebook Windows": ("laptop", "layout-grid"),
    "Old Phone": "phone",
    "Phone": "phone-call",
    "Power Meter": "circle-gauge",
    "Printer": "printer",
    "Set-top Box": "tv-minimal-play",
    "Set-top Box TV 4": "tv-minimal-play",
    "Set-top Box TV Play": "tv-minimal-play",
    "Set-top Box TV UHD": "tv-minimal-play",
    "Set-top Box TV Universal": "tv-minimal-play",
    "Simple Button": "toggle-right",
    "Color Bulb": "lightbulb",
    "Smart Plug": "plug",
    "Mobile": "smartphone",
    "Mobile Android": ("smartphone", "bot"),
    "Mobile iOS": ("smartphone", "apple"),
    "Mobile Windows": ("smartphone", "layout-grid"),
    "Smoke Detector": "siren",
    "Disk": "hard-drive",
    "Switch4": "network",
    "Switch8": "network",
    "Tablet": "tablet",
    "Tablet Android": ("tablet", "bot"),
    "Tablet iOS": ("tablet", "apple"),
    "Tablet Windows": ("tablet", "layout-grid"),
    "TV": "tv",
    "TVKey": "cast",
    "TVKey v2": "cast",
    "USBKey": "usb",
    "WiFi_Access_Point": "router",
    "Window Sensor": "blinds",
    "Computer": ("monitor", "layout-grid"),
    "SAH AP": "router",
    "repeteurwifi6": "router",
    "repeteurwifi7": "router",
    "HNID_WIFI_EXTENDER_PLUS": "router"
}
