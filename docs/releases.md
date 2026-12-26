# Release Notes

## Version 0.1.0

Initial release of `panel-vizzu`, taking over the `Vizzu` pane that previously shipped in Panel core as `pn.pane.Vizzu`.

The pane keeps the public API of `pn.pane.Vizzu` and loads Vizzu 0.17.1 on demand without `pn.extension("vizzu")`. Panel servers and Jupyter with the Panel server extension serve the JavaScript bundle and `cvizzu.wasm` locally. In release builds, other notebooks and HTML exports load both files from the versioned HoloViz CDN by default. Use `chart.save("chart.html", resources="inline")` to embed both files for offline use.

See [Migrating from Panel](migration.md).
