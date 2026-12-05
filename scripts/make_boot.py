# Genera src/xc3_boot.cpp a partir de xc2_boot.cpp del port del XC2 (sin modificar el original).
# El sdk, los subsdk y el rtld de XC3 NS2 son idénticos a los de XC2 3.0.1 (mismos build id): sus arreglos quedan
# tal cual. Solo se apagan los ganchos atados al main de XC2.
import sys
src = open(sys.argv[1], encoding='utf-8').read()

def sub(old, new, count=1):
    global src
    n = src.count(old)
    if n < 1 or (count == 1 and n != 1):
        sys.exit('no encontrado (o repetido %d veces): %r' % (n, old[:80]))
    src = src.replace(old, new)

sub('#include "xc2ns2/xc2ns2_game.h"', '#include "xc3ns2/xc3ns2_game.h"')
sub('nxrt_register_game_xc2ns2_core();', 'nxrt_register_game_xc3ns2_core();')
sub('const char *logp = "xc2_boot.log";', 'const char *logp = "xc3_boot.log";')
sub('nxrt::config_set("process", "program_id", "0x0100E95004038000");', 'nxrt::config_set("process", "program_id", "0x010074F013262000");')
a = src.index('    _putenv_s("NXRT_TITLE_SUPPORTED_LANGUAGES"')
b = src.index('\n', a)
src = src[:a] + '    // (XC3: sin lista de idiomas fija del XC2)' + src[b:]
a = src.index('    if (std::getenv("XC2_MODEL_PROBE")) arm_model_probe(main_base);')
b = src.index('    // XC2_301_BOOTPARAM=1 (HANDOVER 89)')
src = src[:a] + '#if 0  // XC3: ganchos del main de XC2, no aplican\n' + src[a:b] + '#endif\n' + src[b:]
a = src.index('    nxrt::hook_add_entry(main_base + 0x77ef28,')
b = src.index('    // The game reaches NVN only through `nvnBootstrapLoader`')
src = src[:a] + '\n#if 0  // XC3: ganchos de depuración del main de XC2\n' + src[a:b] + '#endif\n' + src[b:]
src = src.replace('void xc2_audio301_install();', 'void xc2_audio301_install();\nextern "C" void xc3_fixes_install(uint64_t main_base);   // xc3_fixes.cpp', 1)
src = '#define XC2_MODULES_7 1   // XC3: los 7 módulos (subsdk1-3 incluidos)\n' + src
# XC3 usa el mismo sdk: Opus por hardware y OutputStream reemplazados siempre (x2_opus301.cpp / x2_audio301.cpp).
src = src.replace('#endif\n    // The game reaches NVN only through', '#endif\n    xc2_opus301_install();   // XC3: siempre\n    xc2_audio301_install();\n    xc3_fixes_install(main_base);   // XC3: src/xc3_fixes.cpp (sites/sites-main.txt)\n    // The game reaches NVN only through', 1)
assert 'xc2_opus301_install();   // XC3' in src
open(sys.argv[2], 'w', encoding='utf-8').write(src)
print('ok')
