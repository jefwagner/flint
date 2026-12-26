# Rounded Floating Point Arithmetic

This package implements a rounded **fl**oating point **int**ervals or `flint` data-type
in python and NumPy. The floating point interval type contains a pair of numbers that
define the endpoint of an interval, and the exact value of a computation lies somewhere
in that interval (see [below](#what-is-guaranteed) for which operations). This type
addresses one shortcoming of floating point numbers: equality comparisons. For this
package, the equality operator for flints is implemented such that any overlap of the
interval will be treated as equal, and should be though of as 'could be equal'.

To use in python, import the flint package and declare the number as a flint type.
```py
from flint import flint

# Floating point numbers sometimes don't make sense
a = 0.2
b = 0.6
# This evaluate to False
print( (a+a+a) == b )

# Rounded floating point intervals will fix these issues
x = flint(0.2)
y = flint(0.6)
# This evalautes to True
print( (x+x+x) == y )
```

To use with NumPy, import NumPy as well and mark the array's dtype as `flint`.
```py
import numpy as np
from flint import flint

a = np.fill((3,), 0.2, dtype=flint)
b = flint(0.6)
# This evaluates to True
print( np.sum(a) == b )
```

### What is guaranteed

The result is guaranteed to contain the exact value for `+`, `-`, `*`, `/`, `sqrt` and
`abs`. For `*` and `/`, this needs operands with finite bounds.

The other math functions (`sin`, `exp`, `log`, `**` and so on) are approximate for now.
Their intervals usually contain the exact value, but they rely on the accuracy of your
system's math library, and some miss a minimum, maximum or pole inside a wide interval:
`sin` of the interval from 0 to 5 leaves out -1, for example.

Further useage examples as well as a full API can be found on the [project homepage](https://jefwagner.github.io/flint/)

# Installation

Binary packages are avialable from [PyPI](https://pypi.org). Use `pip` to install the
binary package.
```sh
> python -m pip install numpy-flint
```

If there not a version for your system, you can visit the [project homepage](https://jefwagner.github.io/flint/) 
which has instructions on building from source or contributing to the project.

### License

Copyright (c) 2023-2026 Jef Wagner. Released under the [MIT License](LICENSE).
