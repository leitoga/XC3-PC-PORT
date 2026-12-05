# SPDX-License-Identifier: GPL-3.0-or-later
"""Xenoblade Chronicles 3 - Nintendo Switch 2 Edition (program 040074F013262001, v12.0.0 / 786432).

The sdk, subsdk0-3 and rtld are byte-identical to Xenoblade Chronicles 2 NS2 Edition 3.0.1 (same build ids), so the
module layout and bases are the XC2 retail ones; only main is new.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from nxrecomp.config import GameConfig, ModuleSpec          # noqa: E402


class Config(GameConfig):
    name = 'xc3ns2'
    title_id = '040074F013262001'
    version = 'NS2 Edition 12.0.0'
    build_id = 'D93B70BCB9347C11C815F29B6F18BDA0C4ACBEF1'      # main
    build_ids = {
        'main': 'D93B70BCB9347C11C815F29B6F18BDA0C4ACBEF1',
        'sdk': '41D4DE4A3B78214AD20C896960DF0E5EA0ED595F',
        'subsdk0': '593524E167FECD3C7A42A184C9DA3963B207F7C4',
        'subsdk1': 'E07DB55579B1943E3CD867967ED9A05A309BF2CD',
        'subsdk2': '9A28F421C8E4E9FDA325FDCD963C93F9AA05E12B',
        'subsdk3': '07E685D1C23A77A389FD205288AE904C34E059A0',
        'rtld': 'D7A368B573CE3DEF3C8EF1ADEBE16D91DC45608F',
    }
    modules = [
        ModuleSpec('main', 0x7100000000, 'main'),
        ModuleSpec('sdk', 0x7500000000, 'sdk'),
        ModuleSpec('subsdk0', 0x7600000000, 'subsdk0'),
        ModuleSpec('rtld', 0x7700000000, 'rtld'),
        ModuleSpec('subsdk1', 0x7640000000, 'subsdk1'),
        ModuleSpec('subsdk2', 0x7680000000, 'subsdk2'),
        ModuleSpec('subsdk3', 0x76C0000000, 'subsdk3'),
    ]
    overrides = {}
    # Same rtld as XC2 3.0.1.
    # sdk: las 16 rutinas NEON de libjpeg-turbo (color / upsampling) que nn::image::JpegDecoder llama por puntero desde la tabla
    # de sdk+0xe74ef8; no tienen símbolo y quedaban dentro de otra función (GUEST TRAP al entrar al juego, 2026-12-05).
    extra_entries = {'rtld': [0x0, 0x1470],
                     'sdk': [0x5bf50, 0x5c1b8, 0x5c420, 0x5c688, 0x5c8f0, 0x5cb58, 0x5d034, 0x5d354, 0x5d674, 0x5d938,
                             0x5dbfc, 0x5dec0, 0x5e184, 0x5e448, 0x5e70c, 0x5ea88]}
    patches = None
