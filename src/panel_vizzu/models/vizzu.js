import Vizzu from "vizzu"
import wasmFile from "vizzu/cvizzu.wasm"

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

function isPlainObject(val) {
  return val != null && typeof val === "object" && !Array.isArray(val)
}

function seriesRefsValid(spec, columns) {
  if (spec == null) {
    return true
  }
  if (typeof spec === "string") {
    const aggregate = spec.match(/^\w+\((.*?)\)$/)
    if (aggregate) {
      return aggregate[1] === "" ? columns.size > 0 : columns.has(aggregate[1])
    }
    return columns.has(spec)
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

function validConfig(config, columns) {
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
  const {preset, ...cfg} = rawConfig ?? {}
  if ("channels" in cfg && isPlainObject(cfg.channels)) {
    cfg.channels = {...cfg.channels}
  }
  return preset == null ? cfg : Vizzu.presets[preset](cfg)
}

function buildData(columns, source) {
  const series = columns.map((column) => {
    const type = ["datetime", "date"].includes(column.type) ? "dimension" : column.type
    const data = source.get_array(column.name)
    const values = type === "dimension" ? Array.from(data, String) : Array.from(data)
    return {...column, type, values}
  })
  return {series}
}

function buildAnimOptions(model) {
  const duration = `${model.duration}ms`
  return Object.keys(model.animation).length ? {duration, ...model.animation} : duration
}

export function render({model, el}) {
  const container = document.createElement("div")
  container.setAttribute("role", "img")
  container.style.width = "100%"
  container.style.height = "100%"
  el.append(container)

  const pending = new Set(["config", "data", "style"])
  let unapplied = new Set()
  let timeout
  let animating = false
  let initialized = false
  let rendered = false
  let destroyed = false

  const wasmUrl = model.esm_constants.wasmUrl ?? new URL(wasmFile, import.meta.url).href
  Vizzu.options({wasmUrl})
  const chart = new Vizzu(container)

  async function flush() {
    if (!initialized || destroyed || animating || !pending.size) {
      return
    }
    // Retry a failed batch only when another change arrives.
    const updates = new Set([...unapplied, ...pending])
    // Column metadata and the source can arrive in separate notebook messages.
    const columns = new Set(model._source.columns())
    if (updates.has("data") && (
      model._columns.length !== columns.size || model._columns.some(({name}) => !columns.has(name))
    )) {
      return
    }
    if (model.config && !validConfig(model.config, columns)) {
      console.warn("Vizzu config not valid given current data.")
      return
    }
    pending.clear()
    animating = true
    try {
      const change = {}
      if (updates.has("config")) {
        change.config = buildConfig(model.config)
      }
      if (updates.has("data")) {
        change.data = buildData(model._columns, model._source)
      }
      if (updates.has("style")) {
        change.style = model.style || {}
      }
      await chart.animate(change, rendered ? buildAnimOptions(model) : "0ms")
      rendered = true
      unapplied.clear()
      if (change.config) {
        if (typeof change.config.title === "string") {
          container.setAttribute("aria-label", change.config.title)
        } else {
          container.removeAttribute("aria-label")
        }
      }
    } catch (error) {
      unapplied = updates
      if (!destroyed) {
        console.warn("Vizzu animation failed:", error)
      }
    } finally {
      animating = false
      flush()
    }
  }

  const queue = (prop) => {
    pending.add(prop)
    clearTimeout(timeout)
    timeout = setTimeout(flush, 20)
  }

  chart.initializing.then((vizzu) => {
    if (destroyed) {
      vizzu.detach()
      return
    }
    initialized = true
    vizzu.feature({
      meta: {name: "recoverAnimationQueue"},
      hooks: {
        registerAnimation(context, next) {
          // Vizzu chains each animation onto the previous promise, even if it rejected.
          context.promise = context.promise.catch(() => vizzu)
          next()
        },
      },
    })
    vizzu.on("click", (event) => {
      model.send_msg({
        type: "click",
        data: {...(event.target || {}), ...(event.detail || {})},
      })
    })
    vizzu.feature("tooltip", Boolean(model.tooltip))
    flush()
  }).catch((error) => {
    if (!destroyed) {
      console.error("Vizzu initialization failed:", error)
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
  const signals = [source.properties.data.change, source.streaming, source.patching]
  for (const signal of signals) {
    signal.connect(onData)
  }

  model.on("remove", () => {
    destroyed = true
    clearTimeout(timeout)
    for (const signal of signals) {
      signal.disconnect(onData)
    }
    if (initialized) {
      chart.detach()
    }
  })
}
