# Building the documentation

If you've already [set up your environment][environment], you can build the
documentation site and watch the repo for changes:

```shell
./noxfile.py -s docs-serve
```

## Checking links

CI builds the docs and checks every link in the output with
[lychee](https://lychee.cli.rs/), configured in `lychee.toml`. To run the same
check locally:

```shell
./noxfile.py -s docs-build
lychee --root-dir "$PWD/build" \
  --remap "^https://github\.com/edgarrmondragon/citric/(?:tree|blob)/main/([^?#]*).* file://$PWD/\$1" \
  'build/**/*.html'
```

The `--remap` option checks links to this repository's `main` branch against
your checkout, so files added on your branch don't show up as broken.

[environment]: /contributing/environment
