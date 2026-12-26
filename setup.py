#!/usr/bin/env python
# -*- coding: utf-8 -*-
## @file setup.py Python/Numpy interface for flints
"""\
This package creates a rounded floating point interval (flint) type in python
and extends the type to numpy allowing for the creation and manipulation of
arrays of flints. All the arithmetic operations as well as a few elementary
mathematical functions are enabled for them. The core code is written in c...
because 'why not?'
"""
# Copyright (c) 2023, Jef Wagner <jefwagner@gmail.com>
# SPDX-License-Identifier: MIT

import glob
import os
import shutil
import struct
import subprocess
import sys

from setuptools import setup, Extension
from setuptools.command.build_ext import build_ext
import numpy as np

# The correctly rounded math functions, see vendor/core-math. They need 128 bit
# integers, which compilers only have for 64 bit targets. FLINT_SYSTEM_MATH=1
# builds without them, with the system's math library.
CORE_MATH = 'vendor/core-math'
USE_CORE_MATH = (struct.calcsize('P') == 8
                 and os.environ.get('FLINT_SYSTEM_MATH') != '1')
core_math_functions = (
    'pow hypot atan2 cbrt exp exp2 expm1 log log2 log10 log1p sin cos tan '
    'asin acos atan sinh cosh tanh asinh acosh atanh').split()
core_math_sources = [f'{CORE_MATH}/{name}/{name}{variant}.c'
                     for name in core_math_functions
                     for variant in ('', '_fma')]
# MSVC can't compile CORE-MATH, so on Windows clang-cl does
USE_CLANG_CL = USE_CORE_MATH and sys.platform == 'win32'


def find_clang_cl():
    """The clang-cl of Visual Studio or its Build Tools, or one on the PATH"""
    vswhere = os.path.join(os.environ.get('ProgramFiles(x86)', ''),
                           'Microsoft Visual Studio', 'Installer', 'vswhere.exe')
    if os.path.exists(vswhere):
        found = subprocess.run(
            [vswhere, '-products', '*', '-sort', '-property', 'installationPath'],
            capture_output=True, text=True, check=True).stdout
        for path in found.splitlines():
            clang_cl = os.path.join(path, 'VC', 'Tools', 'Llvm', 'x64', 'bin',
                                    'clang-cl.exe')
            if os.path.exists(clang_cl):
                return clang_cl
    clang_cl = shutil.which('clang-cl')
    if clang_cl is None:
        raise RuntimeError(
            "flint needs Clang on Windows: add 'C++ Clang Compiler for Windows' "
            "in the Visual Studio Installer, or set FLINT_SYSTEM_MATH=1 to "
            "build with the less accurate system math library")
    return clang_cl


class build_ext_clang_cl(build_ext):
    """Compiles CORE-MATH with clang-cl, and links it into the extension"""
    def build_extension(self, ext):
        clang_cl = find_clang_cl()
        folder = os.path.join(self.build_temp, 'core-math')
        os.makedirs(folder, exist_ok=True)
        for source in core_math_sources:
            name = os.path.splitext(os.path.basename(source))[0]
            target = os.path.join(folder, name + '.obj')
            command = [clang_cl, '--target=x86_64-pc-windows-msvc', '/nologo',
                       '/c', '/O2', '/MD', '/clang:-ffp-contract=off',
                       '/Fo' + target, source]
            print(' '.join(command), flush=True)
            subprocess.run(command, check=True)
            if target not in ext.extra_objects:
                ext.extra_objects.append(target)
        super().build_extension(ext)


extension = Extension(
    name='flint.numpy_flint',
    sources=['src/flint/numpy_flint.c'],
    depends=[
        'src/flint/flint.h',
        'src/flint/numpy_flint.h',
        'src/flint/numpy_flint.c',
    ],
    include_dirs=[np.get_include()],
)
if USE_CORE_MATH:
    extension.define_macros.append(('FLINT_CORE_MATH', '1'))
    extension.include_dirs.append(CORE_MATH)
    # The headers, and the sources too: the _fma.c files include the others
    extension.depends += sorted(glob.glob(f'{CORE_MATH}/*.h')
                                + glob.glob(f'{CORE_MATH}/*/*.[ch]'))
    if not USE_CLANG_CL:
        extension.sources += core_math_sources
        # Fused operations that aren't in the source would change the results
        extension.extra_compile_args.append('-ffp-contract=off')

setup(
    ext_modules=[extension],
    cmdclass={'build_ext': build_ext_clang_cl} if USE_CLANG_CL else {},
)
