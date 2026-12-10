# Release Notes

## Version 0.1.0

Initial release of `panel-vizzu`, taking over the `Vizzu` pane that previously shipped in Panel core as `pn.pane.Vizzu`.

The pane preserves the public API and behavior of `pn.pane.Vizzu`. The frontend has been reimplemented on Panel's `JSComponent` as a self-contained ESM bundle embedding Vizzu 0.17.1 and its WebAssembly module, loaded on demand without requiring `pn.extension("vizzu")` or CDN access. See [Migrating from Panel](migration.md) for migration notes.
