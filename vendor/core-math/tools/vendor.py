"""Copy the functions that flint needs from CORE-MATH, and adapt them

usage: python vendor.py <core-math checkout>

Every change to CORE-MATH's files is made here, see ../README.md. check()
stops if an update brings something that the changes don't catch.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
FILES = {
    "pow": ["pow.c", "pow.h", "dint.h", "qint.h"],
    "log": ["log.c", "dint.h"], "log10": ["log10.c", "dint.h"],
    "log1p": ["log1p.c", "dint.h"], "atan2": ["atan2.c", "tint.h"],
    **{name: [name + ".c"] for name in (
        "sin", "cos", "tan", "cbrt", "exp", "exp2", "expm1", "log2", "asin",
        "acos", "atan", "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
        "hypot")},
}
FUNCTIONS = sorted(FILES)


def adapt(text):
    # 1. Windows has a 32-bit long. Integer literals only: not the end of a
    #    hex float such as 0x1.8p0
    text = re.sub(r"(?<![.\w])(0[xX][0-9a-fA-F]+|\d+)([uU]?)[lL]\b",
                  r"\1\2ll", text)
    text = re.sub(r"\b__builtin_(clz|ctz)l\b", r"__builtin_\1ll", text)
    text = re.sub(r"\(long\) ?(?=\w)", "(int64_t)", text)
    #    __builtin_expect takes a long
    text = re.sub(r"__builtin_expect ?\((_?e), ?1\)",
                  r"__builtin_expect (\1 != 0, 1)", text)
    text = re.sub(r"\blong (?=dtoi\b|dn\b)", "int64_t ", text)

    # 2. roundeven can be a call to a C library function that isn't everywhere
    text = re.sub(
        r"/\* __builtin_roundeven was introduced in gcc 10:.*?"
        r"^#endif\n(?=\n|typedef|static|/)",
        '#include "../flint_roundeven.h"\n', text, flags=re.S | re.M)

    # 3. __int128 only: gcc and clang have had it for longer than _BitInt
    text = re.sub(
        r"#if [^\n]*__clang_major__ >= 14[^\n]*\n"
        r"typedef unsigned _BitInt\(128\) u128;\n#else\n"
        r"(typedef unsigned __int128 u128;\n)#endif\n", r"\1", text)

    # 4. No output: remove the functions for debugging
    text = re.sub(r"(//[^\n]*\n)?static inline void\s+print_\w+ ?\([^)]*\)"
                  r"\s*\{.*?\n\}\n", "", text, flags=re.S)
    return text


def adapt_exits(text, where):
    """Where the last rounding test fails, return the result all the same: it
    is within 1 ULP, and that is what flint allows for"""
    if where == "pow/pow.c":
        start = text.index('  printf ("Unexpected worst-case found.\\n");')
        end = text.index("  exit (1);\n", start) + len("  exit (1);\n")
        text = (text[:start]
                + "  /* flint: not provably rounded correctly, but within 1 ULP */\n"
                  "  qZ.sgn = s == -1.0;\n"
                  "  return qint_tod (&qZ);\n" + text[end:])
    if where == "atan2/tint.h":
        start = text.index("  if (__builtin_expect (mm == 0 || ~mm == 0, 0))\n")
        end = text.index("      exit (1);\n    }\n", start)
        end += len("      exit (1);\n    }\n")
        text = (text[:start]
                + "  /* flint: then this returns a result within 1 ULP */\n"
                + text[end:])
    return text


def check(text, where):
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    for pattern in (r"\bexit\b", r"\babort\b", r"printf", r"_BitInt",
                    r"__builtin_roundeven", r"(?<!long )\blong\b(?! long)",
                    r"(?<![.\w])(0[xX][0-9a-fA-F]+|\d+)[uU]?[lL]\b",
                    r"__builtin_c[lt]zl\b"):
        found = re.search(pattern, code)
        if found:
            line = code[code.rfind("\n", 0, found.start()) + 1:
                        code.find("\n", found.end())]
            raise SystemExit(f"{where}: still has {pattern}: {line}")


def main(upstream):
    for name, files in FILES.items():
        (HERE / name).mkdir(exist_ok=True)
        for file in files:
            where = f"{name}/{file}"
            text = (upstream / "src/binary64" / where).read_text()
            text = adapt_exits(adapt(text), where)
            text = re.sub(r"#\s*include <(stdio|stdlib)\.h>[^\n]*\n", "", text)
            check(text, where)
            (HERE / where).write_text(text)
        fma = (f"/* flint: {name}.c for x86-64 CPUs with FMA, empty elsewhere */\n"
               "#ifdef __x86_64__\n"
               '#include "../fma_begin.h"\n'
               f'#include "{name}.c"\n'
               '#include "../fma_end.h"\n'
               "#else\n"
               "typedef int flint_not_empty;\n"
               "#endif\n")
        (HERE / name / f"{name}_fma.c").write_text(fma)
    (HERE / "LICENSE").write_text(
        "The files in the folders " + ", ".join(FUNCTIONS) + ",\n"
        "except those that end with _fma.c, are part of the CORE-MATH project\n"
        "(https://core-math.gitlabpages.inria.fr/), with small changes for flint.\n"
        "Each file names its authors.\n\n"
        + (upstream / "LICENSE").read_text())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
