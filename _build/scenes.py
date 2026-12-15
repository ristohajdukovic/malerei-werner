"""Flat illustrations of one Altbau room: before, during, after (same view from the door).

These are drawings, not photographs, and are labelled as such on the page. They stand in for
real project photos until a real, approved project exists. Colours are fixed (not themed) so the
three views stay comparable in light and dark mode.
"""

ALT = {
    'vorher': 'Illustration eines Altbau-Zimmers vor dem Streichen: vergilbte Wände, Risse, ein Wasserfleck an der Decke, ein Bild an der Wand.',
    'waehrend': 'Illustration desselben Zimmers während der Arbeit: Boden und Sofa abgedeckt, Kanten abgeklebt, die linke Wandhälfte frisch gestrichen, eine Leiter.',
    'nachher': 'Illustration desselben Zimmers nach dem Ausmalen: helle, saubere Wände und Decke, weiße Fensterrahmen, Licht auf dem Parkett.',
}

# one palette per state
PAL = {
    'vorher':  dict(back='#d9cda7', left='#cdc19a', right='#c4b88f', ceil='#e6deC2', floor='#a98251', sill='#e0d6b3', frame='#e2d9b8', sky='#c3d9e8', skirt='#b9ab85', corn='#d4c8a0'),
    'waehrend': dict(back='#d9cda7', left='#cdc19a', right='#c4b88f', ceil='#fbf9f4', floor='#a98251', sill='#e0d6b3', frame='#e2d9b8', sky='#c9e0ee', skirt='#b9ab85', corn='#d4c8a0'),
    'nachher': dict(back='#f6f1e7', left='#ece5d8', right='#e3dbcb', ceil='#fcfaf5', floor='#c49b63', sill='#ffffff', frame='#ffffff', sky='#d4eaf7', skirt='#ffffff', corn='#ffffff'),
}


def _floor_lines(op):
    out = []
    for i in range(1, 8):
        xb, xf = 100 + 25 * i, 50 * i
        out.append(f'M{xb} 160L{xf} 270')
    return f'<path d="{"".join(out)}" stroke="#4a3418" stroke-opacity="{op}" stroke-width="1.4" fill="none"/>'


def scene(key):
    c = PAL[key]
    done, mid, before = key == 'nachher', key == 'waehrend', key == 'vorher'
    s = []
    a = s.append
    # room shell
    a(f'<path d="M0 0H400L300 52H100Z" fill="{c["ceil"]}"/>')
    a(f'<path d="M0 0L100 52V160L0 270Z" fill="{c["left"]}"/>')
    a(f'<path d="M400 0L300 52V160L400 270Z" fill="{c["right"]}"/>')
    a(f'<rect x="100" y="52" width="200" height="108" fill="{c["back"]}"/>')
    a(f'<path d="M0 270L100 160H300L400 270Z" fill="{c["floor"]}"/>')
    a(_floor_lines('.22'))
    if done:   # light from the window onto the parquet
        a('<path d="M174 160H228L318 262H196Z" fill="#fff2c4" opacity=".36"/>')
    # cornice and skirting
    a(f'<rect x="100" y="52" width="200" height="6" fill="{c["corn"]}"/>')
    a(f'<path d="M0 0L100 52V58L0 8Z" fill="{c["corn"]}" opacity=".75"/><path d="M400 0L300 52V58L400 8Z" fill="{c["corn"]}" opacity=".75"/>')
    a(f'<rect x="100" y="153" width="200" height="7" fill="{c["skirt"]}"/>')
    a(f'<path d="M0 262L100 153V160L0 270Z" fill="{c["skirt"]}"/><path d="M400 262L300 153V160L400 270Z" fill="{c["skirt"]}"/>')

    if mid:    # left half freshly painted
        a('<path d="M0 0L100 52V160L0 270Z" fill="#ece5d8"/>')
        a('<rect x="100" y="58" width="140" height="95" fill="#f6f1e7"/>')
        a('<rect x="239" y="58" width="3" height="95" fill="#ffffff" opacity=".7"/>')
        a('<path d="M0 0L100 52V58L0 8Z" fill="#ffffff" opacity=".85"/><rect x="100" y="52" width="140" height="6" fill="#ffffff"/>')
        a('<rect x="100" y="153" width="140" height="7" fill="#d8d0bd"/>')

    # window (double casement with transom)
    a(f'<rect x="170" y="62" width="60" height="92" rx="2" fill="{c["frame"]}"/>')
    a(f'<rect x="175" y="67" width="50" height="82" fill="{c["sky"]}"/>')
    a(f'<path d="M200 67V149M175 100H225" stroke="{c["frame"]}" stroke-width="3.5"/>')
    a(f'<rect x="164" y="154" width="72" height="6" rx="1" fill="{c["sill"]}"/>')
    a('<path d="M182 76L194 74M208 118L218 116" stroke="#ffffff" stroke-width="2" opacity=".6" stroke-linecap="round"/>')

    if before:   # wear: stain, cracks, peeling, nail holes, scuffs
        a('<ellipse cx="132" cy="38" rx="30" ry="9" fill="#b6a273" opacity=".5"/><ellipse cx="132" cy="38" rx="17" ry="5" fill="#a38f5f" opacity=".35"/>')
        a('<path d="M258 62l-6 14l8 9l-5 13M118 122l8-10l-4-12M40 118l10-14l-3-12" fill="none" stroke="#8c805f" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
        a('<path d="M104 86l16-3l9 8l-4 12l-14 3l-9-9z" fill="#e8dfc4" stroke="#b5a77d" stroke-width="1.4" stroke-linejoin="round"/>')
        a('<g fill="#7d7258"><circle cx="262" cy="108" r="1.4"/><circle cx="276" cy="82" r="1.4"/><circle cx="246" cy="126" r="1.4"/><circle cx="124" cy="132" r="1.4"/></g>')
        a('<path d="M248 150l10-2M284 148l7-1M112 148l8-2" stroke="#8c7f5c" stroke-width="2" stroke-linecap="round" opacity=".7"/>')
    if mid:    # cracks filled on the unpainted part
        a('<g fill="#ffffff" opacity=".9"><path d="M255 64l-5 13l7 8l-4 12" fill="none" stroke="#fffdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="262" cy="108" rx="4" ry="3"/><ellipse cx="276" cy="82" rx="4" ry="3"/><ellipse cx="246" cy="126" rx="4" ry="3"/></g>')
    if not mid:   # the picture, same place before and after
        a(f'<rect x="246" y="74" width="40" height="30" rx="1.5" fill="{"#fffdf8" if done else "#c9b88a"}" stroke="{"#9a8f78" if done else "#8c7c52"}" stroke-width="2.5"/>')
        a(f'<path d="M252 98l9-11l7 7l6-6l10 10z" fill="{"#8aa88a" if done else "#8f9a7a"}"/><circle cx="276" cy="83" r="3" fill="{"#e9b872" if done else "#b79b62"}"/>')

    if mid:    # masking tape on window frame and skirting
        a('<path d="M168 60H232V156H168Z" fill="none" stroke="#e7b94a" stroke-width="3.2" stroke-linejoin="round" opacity=".95"/>')
        a('<path d="M100 151H240" stroke="#e7b94a" stroke-width="3.2"/>')

    # sofa (covered while the work is going on)
    if mid:
        a('<ellipse cx="200" cy="158" rx="96" ry="6" fill="#000" opacity=".16"/>')
        a('<path d="M118 160V132Q118 118 132 118H268Q282 118 282 132V160Z" fill="#e8ecee"/>')
        a('<path d="M118 160V146Q150 138 200 144Q250 138 282 146V160Z" fill="#d6dde0"/>')
        a('<path d="M158 120l6 38M200 118v40M242 120l-6 38" stroke="#b9c3c8" stroke-width="2" fill="none" stroke-linecap="round"/>')
    else:
        a('<ellipse cx="200" cy="159" rx="96" ry="6" fill="#000" opacity=".16"/>')
        a('<rect x="122" y="118" width="156" height="30" rx="8" fill="#5e7f96"/>')
        a('<rect x="114" y="126" width="22" height="32" rx="8" fill="#527188"/><rect x="264" y="126" width="22" height="32" rx="8" fill="#527188"/>')
        a('<rect x="134" y="134" width="132" height="22" rx="6" fill="#6e90a8"/>')
        a('<path d="M200 135V156" stroke="#5e7f96" stroke-width="2"/>')
        a('<rect x="142" y="140" width="22" height="14" rx="5" fill="#e0b46b"/>' if done else '<rect x="142" y="140" width="22" height="14" rx="5" fill="#cfae74"/>')

    # floor covering during the work
    if mid:
        a('<path d="M12 262L106 164H294L388 262Z" fill="#d3dce0" opacity=".96"/>')
        a('<path d="M60 262L134 164M150 262L172 164M250 262L232 164M336 262L282 164M40 230H360M80 196H320" stroke="#b6c1c6" stroke-width="1.6" fill="none" opacity=".9"/>')
        # paint bucket and tray
        a('<ellipse cx="168" cy="236" rx="19" ry="5" fill="#000" opacity=".18"/><path d="M152 212L155 236H181L184 212Z" fill="#c4c9ce"/><ellipse cx="168" cy="212" rx="16" ry="4.5" fill="#f6f1e7"/><path d="M152 212Q168 192 184 212" fill="none" stroke="#8d949a" stroke-width="2"/>')
        # ladder
        a('<path d="M318 96L306 238M350 96L362 238" stroke="#a9b3b9" stroke-width="4" stroke-linecap="round"/>')
        a('<path d="M316 116H352M314 144H354M311 172H357M309 200H359M307 228H361" stroke="#a9b3b9" stroke-width="3" stroke-linecap="round"/>')
        a('<rect x="312" y="88" width="44" height="8" rx="2" fill="#8d979d"/>')
        # roller at the wet edge
        a('<rect x="224" y="96" width="34" height="13" rx="6.5" fill="#f1ede3" stroke="#a69f8b" stroke-width="1.6"/>')
        a('<path d="M241 109V118L276 146" fill="none" stroke="#5c5c5c" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
    else:
        # plant and floor lamp
        a('<path d="M112 160l3-20h14l3 20z" fill="#b3714f"/>')
        a(f'<ellipse cx="122" cy="132" rx="12" ry="9" fill="{"#6d9a63" if done else "#7e8f63"}"/><ellipse cx="114" cy="124" rx="8" ry="10" fill="{"#7fae73" if done else "#8a9c6e"}"/><ellipse cx="131" cy="125" rx="8" ry="10" fill="{"#5f8b57" if done else "#74865a"}"/>')
        a('<path d="M296 160V104" stroke="#4a4a48" stroke-width="2.5"/><path d="M286 106l10-20l10 20z" fill="#efe5c8"/>')
    # badge
    a('<rect x="12" y="12" width="88" height="22" rx="11" fill="#fffdf8" opacity=".95"/><text class="sc-t" x="56" y="27.5" text-anchor="middle">Illustration</text>')
    return (f'<svg class="sc" viewBox="0 0 400 270" role="img" aria-label="{ALT[key]}"><defs><clipPath id="cp-{key}"><rect width="400" height="270" rx="14"/></clipPath></defs>'
            f'<g clip-path="url(#cp-{key})">{"".join(s)}</g></svg>')
