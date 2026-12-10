import Vizzu from "vizzu"
import wasmBase64 from "vizzu/cvizzu.wasm"

// Using application/octet-stream tells Vizzu's Emscripten loader to skip
// instantiateStreaming on the data URI and instantiate from ArrayBuffer directly.
Vizzu.options({
  wasmUrl: `data:application/octet-stream;base64,${wasmBase64}`,
})

const VECTORIZED_PROPERTIES = [
  "x",
  "y",
  "color",
  "label",
  "lightness",
  "size",
  "splittedBy",
  "dividedBy",
]

const CHANNEL_SERIES_KEYS = ["set", "attach", "detach"]

function debounce(fn, wait) {
  let timeout = null
  return (...args) => {
    clearTimeout(timeout)
    timeout = setTimeout(() => fn(...args), wait)
  }
}

function isPlainObject(val) {
  return val != null && typeof val === "object" && !Array.isArray(val)
}

function seriesRefsValid(spec, columns) {
  if (spec == null) {
    return true
  }
  if (typeof spec === "string") {
    return columns.includes(spec)
  }
  if (Array.isArray(spec)) {
    return spec.every((item) => seriesRefsValid(item, columns))
  }
  if (isPlainObject(spec)) {
    for (const key of CHANNEL_SERIES_KEYS) {
      if (key in spec && !seriesRefsValid(spec[key], columns)) {
        return false
      }
    }
    return true
  }
  return true
}

function validConfig(config, source) {
  if (!config || !source) {
    return true
  }
  const columns = source.columns()
  if ("channels" in config && isPlainObject(config.channels)) {
    for (const spec of Object.values(config.channels)) {
      if (!seriesRefsValid(spec, columns)) {
        return false
      }
    }
  } else {
    for (const prop of VECTORIZED_PROPERTIES) {
      if (prop in config && !seriesRefsValid(config[prop], columns)) {
        return false
      }
    }
  }
  return true
}

function buildConfig(rawConfig) {
  let cfg = {...(rawConfig || {})}
  if ("channels" in cfg && isPlainObject(cfg.channels)) {
    cfg.channels = {...cfg.channels}
  }
  if (cfg.preset !== undefined) {
    cfg = Vizzu.presets[cfg.preset](cfg)
  }
  return cfg
}

function buildData(columns, source) {
  const series = []
  if (!source) {
    return {series}
  }
  for (const column of columns || []) {
    let values = [...source.get_array(column.name)]
    const type = (column.type === "datetime" || column.type === "date") ? "dimension" : column.type
    if (type === "dimension") {
      values = values.map(String)
    }
    series.push({...column, type, values})
  }
  return {series}
}

function buildAnimOptions(model) {
  const anim = model.animation
  if (isPlainObject(anim) && Object.keys(anim).length > 0) {
    return {duration: `${model.duration}ms`, ...anim}
  }
  return `${model.duration}ms`
}

export function render({model, el}) {
  const container = document.createElement("div")
  container.style.width = "100%"
  container.style.height = "100%"
  el.append(container)

  const pending = []
  let animating = true
  let initialized = false
  let destroyed = false

  const state = {
    config: buildConfig(model.config),
    data: buildData(model._columns, model._source),
    style: model.style || {},
  }
  const chart = new Vizzu(container, state)

  const flush = debounce(() => {
    if (destroyed || animating || pending.length === 0) {
      return
    }
    if (!validConfig(model.config, model._source)) {
      console.warn("Vizzu config not valid given current data.")
      return
    }
    const change = {}
    for (const prop of pending.splice(0, pending.length)) {
      if (prop === "config") {
        change.config = buildConfig(model.config)
      } else if (prop === "data") {
        change.data = buildData(model._columns, model._source)
      } else if (prop === "style") {
        change.style = model.style || {}
      }
    }
    animating = true
    chart.animate(change, buildAnimOptions(model)).then(() => {
      animating = false
      if (!destroyed && pending.length > 0) {
        flush()
      }
    })
  }, 20)

  const queue = (prop) => {
    if (!pending.includes(prop)) {
      pending.push(prop)
    }
    flush()
  }

  chart.initializing.then((vizzu) => {
    if (destroyed) {
      vizzu.detach()
      return
    }
    initialized = true
    vizzu.on("click", (event) => {
      model.send_msg({
        type: "click",
        data: {...(event.target || {}), ...(event.detail || {})},
      })
    })
    vizzu.feature("tooltip", Boolean(model.tooltip))
    animating = false
    if (pending.length > 0) {
      flush()
    }
  })

  model.on("config", () => queue("config"))
  model.on("style", () => queue("style"))
  model.on("_columns", () => queue("data"))
  model.on("tooltip", () => {
    if (initialized && !destroyed) {
      chart.feature("tooltip", Boolean(model.tooltip))
    }
  })

  const source = model._source
  const onData = () => queue("data")
  if (source) {
    source.properties.data.change.connect(onData)
    source.streaming.connect(onData)
    source.patching.connect(onData)
  }

  model.on("remove", () => {
    destroyed = true
    if (source) {
      source.properties.data.change.disconnect(onData)
      source.streaming.disconnect(onData)
      source.patching.disconnect(onData)
    }
    chart.detach()
  })
}
