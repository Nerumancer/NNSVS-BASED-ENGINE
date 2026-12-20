# Vendored NNSVS

`vendor/nnsvs/` is the `nnsvs` Python package from upstream
[`nnsvs/nnsvs`](https://github.com/nnsvs/nnsvs), commit
`4415519486422e01df875f2a8afd69aed76286dc` (version 0.1.2.dev0).

NNSVS is Copyright (c) Ryuichi Yamamoto and contributors and is released
under the MIT License.  The license text is in `vendor/LICENSE.nnsvs`.

The engine imports this copy directly (`PYTHONPATH` includes `vendor/`), so
the engine repo can patch NNSVS where a fix is needed without waiting for an
upstream release.  Changes to the vendored copy should be noted here.

## Local notes

* No code changes yet.
