#!/usr/bin/env python
"""Reading a config and writing it back must not change any action."""
import os
import sys
import tempfile

repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, repo)

KEYS = r'''static struct Key keys[] = {
    { Win, XK_F4, spawn, SHCMD("pavucontrol; pkill -x \"${STATUSBAR:-dwmblocks}\"") },
    { Win, XK_a, spawn, SHCMD("$TERMINAL -e foo") },
    { Win, XK_b, spawn, SHCMD(MAKETERM(TERMINAL, " -e sh -c 'echo $(date)'")) },
    { Win, XK_c, togglescratch, {.ui = 1} },
    { Win, XK_q, killclient, {0} },
};
'''
APPEARANCE = '''const unsigned int borderpx = 3;
static const char *fonts[] = { "Mono:size=16", "Emoji:size=12" };
'''

with tempfile.TemporaryDirectory() as tmp:
    os.environ["XDG_CONFIG_HOME"] = tmp + "/config"
    os.environ["XDG_CACHE_HOME"] = tmp + "/cache"
    import utils as u
    from dwmparser import DwmParse, c

    p = DwmParse()
    os.makedirs(p.data_dir)
    for name, text in (("keys", KEYS), ("appearance", APPEARANCE)):
        with open(f"{p.data_dir}/{name}", "w") as f:
            f.write(text)
    p.get_files("/keys", "/appearance")
    before = u.print_ast_to_c(p.ast[c.KEYS])
    p.table_keys()
    p.table_appearance()
    p.write_tmp_files()
    p.update_keys()
    assert u.print_ast_to_c(p.ast[c.KEYS]) == before

    # a quote typed by the user is escaped once, a menu name stays a menu name
    assert p.make_action('notify-send "hi"') == r'spawn, SHCMD("notify-send \"hi\"")'
    assert p.make_action("TERM(htop)") == 'spawn, SHCMD(MAKETERM(TERMINAL, " -e htop"))'

    # down to one font
    p.tabular_appearance[-1].pop()
    p.write_tmp_files()
    p.update_appearance()
    out = u.print_ast_to_c(p.ast[c.APPEARANCE])
    assert "Mono" in out and "Emoji" not in out, out
print("ok")
