#!/usr/bin/env python3
"""Hack assembler (Nand to Tetris capstone, Part B).
Usage:  python assembler.py Prog.asm [K or roll no.]      -> writes Prog.hack
K = last two digits of your roll number (you may pass the full roll number). K mod 3 picks the extra feature:
  0 -> symbols.txt   1 -> clear error messages with line numbers   2 -> duplicate-label warning
"""
import re, sys
from pathlib import Path

K = 91  # <-- change to the last two digits of YOUR roll number

COMP = {'0': '101010', '1': '111111', '-1': '111010', 'D': '001100', 'A': '110000',
        '!D': '001101', '!A': '110001', '-D': '001111', '-A': '110011', 'D+1': '011111',
        'A+1': '110111', 'D-1': '001110', 'A-1': '110010', 'D+A': '000010', 'D-A': '010011',
        'A-D': '000111', 'D&A': '000000', 'D|A': '010101'}
JUMP = {'': '000', 'JGT': '001', 'JEQ': '010', 'JGE': '011',
        'JLT': '100', 'JNE': '101', 'JLE': '110', 'JMP': '111'}
PREDEFINED = {'SP': 0, 'LCL': 1, 'ARG': 2, 'THIS': 3, 'THAT': 4, 'SCREEN': 16384, 'KBD': 24576}
PREDEFINED.update({f'R{i}': i for i in range(16)})
NAME = re.compile(r'^[A-Za-z_.$:][\w.$:]*$')
DEST = {
    '': '000', 'M': '001', 'D': '010', 'MD': '011',
    'A': '100', 'AM': '101', 'AD': '110', 'AMD': '111',
}


class AssemblerError(Exception):
    pass


def clean(line):
    return re.sub(r'\s+', '', line.split('//')[0])


def assemble(text, k=None, symbols_path=None):
    if k is None:
        k = K
    if not isinstance(k, int) or not 0 <= k <= 99:
        raise AssemblerError("K must be from 0 to 99")

    if hasattr(text, "read_text"):
        source_text = text.read_text(encoding="utf-8")
    elif isinstance(text, str):
        source_text = text
    else:
        source_text = str(text)

    symbols = dict(PREDEFINED)
    labels, errors, warnings, instrs = set(), [], [], []

    # ---- First reading: drop comments/blank lines, note label positions ----
    pc = 0
    for n, raw in enumerate(source_text.splitlines(), 1):
        line = clean(raw)
        if not line:
            continue
        if line.startswith('(') and line.endswith(')'):
            name = line[1:-1]
            if not NAME.match(name):
                errors.append(f'Line {n}: invalid label "{name}"')
                continue
            if name in PREDEFINED:
                errors.append(f'Line {n}: label "{name}" cannot override a predefined symbol')
                continue
            if name in labels:
                warnings.append(f'Line {n}: duplicate label warning - label ({name}) is written twice')
            labels.add(name)
            if name not in symbols:
                symbols[name] = pc
        else:
            instrs.append((n, line))
            pc += 1

    # ---- Second reading: translate to 16 bits, allocate variables from 16 ----
    next_var, out = 16, []
    for n, line in instrs:
        if line[0] == '@':
            arg = line[1:]
            if arg.isdigit() and int(arg) <= 32767:
                value = int(arg)
            elif arg.isdigit():
                errors.append(f'Line {n}: invalid instruction "@{arg}" (maximum 32767)')
                continue
            elif NAME.match(arg):
                if arg not in symbols:
                    symbols[arg] = next_var
                    next_var += 1
                value = symbols[arg]
            else:
                errors.append(f'Line {n}: invalid instruction "{line}"')
                continue
            out.append(format(value, '016b'))
            continue
        dest, comp, jump = '', line, ''
        if '=' in comp:
            dest, comp = comp.split('=', 1)
        if ';' in comp:
            comp, jump = comp.split(';', 1)
        key = comp.replace('M', 'A')
        if (key not in COMP or jump not in JUMP
                or not re.fullmatch(r'[ADM]*', dest) or len(set(dest)) != len(dest)):
            errors.append(f'Line {n}: invalid instruction "{line}"')
            continue
        a = '1' if 'M' in comp else '0'
        d = ''.join('1' if c in dest else '0' for c in 'ADM')
        out.append('111' + a + COMP[key] + d + JUMP[jump])

    user_syms = {name: address for name, address in symbols.items() if name not in PREDEFINED}

    if errors:
        if k % 3 == 1:
            raise AssemblerError("\n".join(errors))
        raise AssemblerError("\n".join(errors))

    saved = ""
    if k % 3 == 0:
        saved = "\n".join(
            f"{name}\t{address}"
            for name, address in sorted(symbols.items(), key=lambda item: item[1])
        ) + "\n"
    if symbols_path is not None:
        symbols_path = symbols_path if hasattr(symbols_path, "write_text") else Path(symbols_path)
        symbols_path.write_text(saved, encoding="utf-8")

    return out, warnings, symbols, saved


def main():
    if len(sys.argv) < 2:
        sys.exit('Usage: python assembler.py Prog.asm [K]')
    path = Path(sys.argv[1])

    output = None
    extra = sys.argv[2:]
    if "-o" in extra:
        index = extra.index("-o")
        if index + 1 >= len(extra):
            sys.exit("Usage: python assembler.py Prog.asm [-o output.hack] [K or roll no.]")
        output = extra[index + 1]
        extra = extra[:index] + extra[index + 2:]
    k = int(re.sub(r'\D', '', extra[0])[-2:]) if extra else K

    try:
        out, warnings, syms, saved = assemble(path, k=k)
    except AssemblerError as error:
        print(str(error))
        sys.exit(1)

    if k % 3 == 2:
        for warning in warnings:
            print(warning)
    if k % 3 == 0:
        Path("symbols.txt").write_text(saved, encoding="utf-8")

    if output is None:
        output = str(path.with_suffix(".hack"))
    Path(output).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{output}: {len(out)} instructions")


if __name__ == '__main__':
    main()
