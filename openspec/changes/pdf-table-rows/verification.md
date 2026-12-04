# Verification: pdf-table-rows

## 1.1 Licenses

Dependency set from `uv pip compile pdfplumber --python-version 3.13` for `x86_64-manylinux_2_28` and `aarch64-manylinux_2_28` (the Docker image platforms). Both resolve to the same 8 packages. Metadata and license files were read from the Linux wheels for both platforms (`pip download --only-binary`), not from a Windows install. `charset-normalizer` is already in `backend/uv.lock`; the other 7 are new.

Stop rule: GPL, AGPL, non-open-source or unclear. Allowed: permissive, and LGPL as a normal library.

| Package | Version | License (from wheel metadata) | New | Verdict |
| --- | --- | --- | --- | --- |
| pdfplumber | 0.11.11 | MIT (classifier + `LICENSE.txt`) | yes | OK |
| pdfminer.six | 20260107 | MIT | yes | OK |
| pypdfium2 | 5.15.2 | BSD-3-Clause, Apache-2.0, bundled third-party licenses (see below) | yes | OK |
| pillow | 13.0.0 | MIT-CMU; bundled libs (see below) | yes | OK |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause | yes | OK |
| cffi | 2.1.1 | MIT-0 | yes | OK |
| pycparser | 3.12 | BSD-3-Clause | yes | OK |
| charset-normalizer | 3.5.3 | MIT | no (in lock) | OK |

### pypdfium2 bundled binary

The Linux wheels (both architectures) ship one native library, `pypdfium2_raw/libpdfium.so`. The wheel carries `LICENSES/` (Apache-2.0, BSD-3-Clause, CC-BY-4.0) and `BUILD_LICENSES/` for what is built in:

- `pdfium-binaries.txt`: MIT (Benoit Blanchon's build). `pdfium.txt`: BSD-3-Clause (PDFium authors).
- Other bundled components are permissive (abseil, freetype, harfbuzz, icu, lcms, libjpeg-turbo, openjpeg, libpng, libtiff, zlib, simdutf, and so on).
- A search of `BUILD_LICENSES/` for GPL/LGPL/MPL/non-commercial terms found two files. `icu.txt` quotes GPL text only for autoconf build scripts, under the "special exception" for files distributed with an Autoconf-generated configure script; these are not linked code. `cibw_musl/libgcc_and_libstdc++.txt` is the GCC runtime exception and applies to musl builds only; the `manylinux` wheels are glibc.
- The `android/`, `cibw_musl/`, `pbin_musl/` and `v8_xfa/` subfolders cover other build variants. Which PDFium variant `libpdfium.so` is does not change the verdict: PDFium is BSD-3-Clause, and V8, which only XFA builds add, is BSD-3-Clause too. The wheel has no V8/XFA module.

### pillow bundled libraries

Both wheels vendor shared libs in `pillow.libs/` (libavif, brotli, freetype, harfbuzz, libjpeg, lcms2, liblzma, openjp2, png16, sharpyuv, tiff, webp, xcb, Xau, zstd). Pillow's `LICENSE` documents them: freetype is dual FTL/GPLv2 (FTL applies; GPL is the alternative, not a requirement); liblzma is public domain (its GPL parts are scripts and build files, "none of these files end up in the binaries"). libXau and libxcb are covered by the X Consortium / MIT text in Pillow's `LICENSE`.

The Pillow SBOM lists `libimagequant` (GPL-3.0-or-later) and `FriBiDi` (LGPL-2.1-or-later) as **optional**. Neither is in `pillow.libs/` or `PIL/` in the wheel, so they are not shipped. Using them would need a source build.

### cryptography

Rust crate `self_cell` is `Apache-2.0 OR GPL-2.0-only`: choose Apache-2.0. The wheel bundles OpenSSL 4.1.1 and states no licence for it. Confirmed from source: `LICENSE.txt` at tag `openssl-4.1.1` (commit 084cfcafe95b030d95397788996ddcd5a2130e80, github.com/openssl/openssl) is the Apache License 2.0. `cryptography` is a new transitive dependency, pulled in by pdfminer.six.

### Verdict

**PASS.** No GPL, AGPL, non-open-source or unclear licence in the shipped Linux set (x86-64 and ARM64), and no LGPL is linked.
