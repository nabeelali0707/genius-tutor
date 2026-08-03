import { useCallback, useEffect, useRef, useState } from 'react'
import mermaid from 'mermaid'
import { Download, Maximize2, ZoomIn, ZoomOut } from 'lucide-react'
import OutputCard from './OutputCard'
import CopyButton from './CopyButton'

const MIN_ZOOM = 0.5
const MAX_ZOOM = 2.5
const ZOOM_STEP = 0.2

/**
 * Mermaid is configured once per page load. `theme: 'base'` plus explicit
 * variables keeps the diagram inside our palette; `themeCSS` is injected into
 * the generated <style> element and overrides the per-section colours Mermaid
 * assigns to mind map nodes by default.
 */
let mermaidReady = false

function initMermaid() {
  if (mermaidReady) return
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: 'loose',
    suppressErrorRendering: true,
    fontFamily: 'Inter, system-ui, sans-serif',
    theme: 'base',
    themeVariables: {
      background: 'transparent',
      fontFamily: 'Inter, system-ui, sans-serif',
      fontSize: '14px',
      primaryColor: '#1f1f22',
      primaryTextColor: '#f4f4f5',
      primaryBorderColor: '#71717a',
      secondaryColor: '#1f1f22',
      tertiaryColor: '#1f1f22',
      mainBkg: '#1f1f22',
      nodeBorder: '#71717a',
      nodeTextColor: '#f4f4f5',
      textColor: '#f4f4f5',
      lineColor: '#52525b',
      // Mind maps cycle through cScale0..n for each branch — pin them all flat.
      ...Object.fromEntries(
        Array.from({ length: 12 }, (_, i) => [`cScale${i}`, '#1f1f22'])
      ),
      ...Object.fromEntries(
        Array.from({ length: 12 }, (_, i) => [`cScaleBorder${i}`, '#71717a'])
      ),
      ...Object.fromEntries(
        Array.from({ length: 12 }, (_, i) => [`cScaleLabel${i}`, '#f4f4f5'])
      ),
    },
    themeCSS: `
      .mindmap-node > rect,
      .mindmap-node > circle,
      .mindmap-node > ellipse,
      .mindmap-node > polygon,
      .mindmap-node > path {
        fill: #1f1f22 !important;
        stroke: #71717a !important;
        stroke-width: 1px !important;
      }
      .mindmap-node .node-line { stroke: #71717a !important; }
      .mindmap-node text,
      .mindmap-node tspan,
      .mindmap-node span,
      span.nodeLabel,
      .nodeLabel p {
        fill: #f4f4f5 !important;
        color: #f4f4f5 !important;
        font-family: Inter, system-ui, sans-serif !important;
      }
      .edge, path.edge, .mindmap-edges path, .edge-thickness-normal {
        stroke: #52525b !important;
        fill: none !important;
      }
    `,
  })
  mermaidReady = true
}

/**
 * Renders the backend's Mermaid `mindmap` source into an inline SVG, with
 * zoom / reset controls, drag-to-pan, and a PNG export.
 */
export default function MindMapViewer({ code, fallbackUsed }) {
  const [svg, setSvg] = useState('')
  const [renderError, setRenderError] = useState(null)
  const [zoom, setZoom] = useState(1)
  const [offset, setOffset] = useState({ x: 0, y: 0 })
  const [dragging, setDragging] = useState(false)

  const stageRef = useRef(null) // element that holds the rendered <svg>
  const dragRef = useRef(null) // pointer + offset snapshot taken on drag start

  // --- render ------------------------------------------------------------- //
  useEffect(() => {
    let cancelled = false
    initMermaid()
    setSvg('')
    setRenderError(null)
    setZoom(1)
    setOffset({ x: 0, y: 0 })

    const id = `mindmap-${Math.random().toString(36).slice(2, 10)}`
    mermaid
      .render(id, code)
      .then(({ svg: markup }) => {
        if (cancelled) return
        // Drop Mermaid's inline max-width so our own zoom transform governs size.
        setSvg(markup.replace(/style="max-width:[^"]*"/, 'style="width:100%;height:auto"'))
      })
      .catch((error) => {
        if (cancelled) return
        console.error('Mermaid failed to render the mind map:', error)
        setRenderError('This diagram could not be drawn. The raw Mermaid source is below.')
      })

    return () => {
      cancelled = true
      // Mermaid leaves its measuring node behind if a render is interrupted.
      document.getElementById(id)?.remove()
      document.getElementById(`d${id}`)?.remove()
    }
  }, [code])

  // --- zoom + pan --------------------------------------------------------- //
  const clampZoom = (value) => Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, Number(value.toFixed(2))))
  const zoomIn = () => setZoom((z) => clampZoom(z + ZOOM_STEP))
  const zoomOut = () => setZoom((z) => clampZoom(z - ZOOM_STEP))
  const reset = () => {
    setZoom(1)
    setOffset({ x: 0, y: 0 })
  }

  const onPointerDown = (event) => {
    if (event.button !== 0) return
    dragRef.current = {
      pointerX: event.clientX,
      pointerY: event.clientY,
      originX: offset.x,
      originY: offset.y,
    }
    setDragging(true)
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  const onPointerMove = (event) => {
    const drag = dragRef.current
    if (!drag) return
    setOffset({
      x: drag.originX + (event.clientX - drag.pointerX),
      y: drag.originY + (event.clientY - drag.pointerY),
    })
  }

  const onPointerUp = (event) => {
    if (!dragRef.current) return
    dragRef.current = null
    setDragging(false)
    event.currentTarget.releasePointerCapture?.(event.pointerId)
  }

  // --- PNG export --------------------------------------------------------- //
  const downloadPng = useCallback(() => {
    const node = stageRef.current?.querySelector('svg')
    if (!node) return

    const [, , boxWidth, boxHeight] = (node.getAttribute('viewBox') || '')
      .split(/[\s,]+/)
      .map(Number)
    const width = boxWidth || node.clientWidth || 1200
    const height = boxHeight || node.clientHeight || 800
    const scale = 2 // export at 2x so the PNG stays sharp

    const clone = node.cloneNode(true)
    clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg')
    clone.setAttribute('width', String(width))
    clone.setAttribute('height', String(height))
    clone.removeAttribute('style')

    const source = new XMLSerializer().serializeToString(clone)
    // A percent-encoded data URI keeps the image same-origin. A blob: URL taints
    // the canvas in Chromium, which makes toDataURL throw a SecurityError.
    const url = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(source)}`

    const image = new Image()
    image.onload = () => {
      const canvas = document.createElement('canvas')
      canvas.width = width * scale
      canvas.height = height * scale
      const context = canvas.getContext('2d')
      context.fillStyle = '#0a0a0b' // opaque background so the PNG is usable anywhere
      context.fillRect(0, 0, canvas.width, canvas.height)
      context.drawImage(image, 0, 0, canvas.width, canvas.height)

      try {
        saveFile(canvas.toDataURL('image/png'), 'genius-tutor-mindmap.png')
      } catch {
        // Some browsers refuse to export a canvas drawn from an SVG that uses
        // foreignObject — hand the user the vector file instead of nothing.
        saveFile(url, 'genius-tutor-mindmap.svg')
      }
    }
    image.onerror = () => saveFile(url, 'genius-tutor-mindmap.svg')
    image.src = url
  }, [])

  // --- toolbar ------------------------------------------------------------ //
  const actions = (
    <>
      <ToolbarButton label="Zoom out" onClick={zoomOut} disabled={zoom <= MIN_ZOOM}>
        <ZoomOut size={15} strokeWidth={1.75} aria-hidden="true" />
      </ToolbarButton>
      <ToolbarButton label="Zoom in" onClick={zoomIn} disabled={zoom >= MAX_ZOOM}>
        <ZoomIn size={15} strokeWidth={1.75} aria-hidden="true" />
      </ToolbarButton>
      <ToolbarButton label="Reset view" onClick={reset} disabled={zoom === 1 && !offset.x && !offset.y}>
        <Maximize2 size={15} strokeWidth={1.75} aria-hidden="true" />
      </ToolbarButton>
      <CopyButton text={code} label="Copy Mermaid source" />
    </>
  )

  return (
    <OutputCard title="Mind Map" actions={actions} fallbackUsed={fallbackUsed} bodyClassName="p-0">
      <div
        className="relative h-[300px] cursor-grab overflow-hidden active:cursor-grabbing sm:h-[380px]"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
      >
        <div
          ref={stageRef}
          className="flex h-full w-full items-center justify-center p-6 [&_svg]:h-auto [&_svg]:max-w-none"
          style={{
            transform: `translate(${offset.x}px, ${offset.y}px) scale(${zoom})`,
            transformOrigin: 'center center',
            transition: dragging ? 'none' : 'transform 150ms ease-out',
          }}
          // Mermaid output is generated from our own backend's sanitised source.
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      </div>

      {renderError && (
        <div className="border-t border-line px-6 py-4">
          <p className="mb-3 text-caption text-secondary">{renderError}</p>
          <pre className="overflow-x-auto rounded-control border border-line bg-elevated p-3 text-caption text-secondary">
            {code}
          </pre>
        </div>
      )}

      <div className="flex items-center justify-between gap-3 border-t border-line px-6 py-3">
        <span className="text-caption text-secondary">
          Drag to pan · {Math.round(zoom * 100)}%
        </span>
        <button
          type="button"
          onClick={downloadPng}
          className="control h-8 px-3 text-caption font-medium"
        >
          <Download size={15} strokeWidth={1.75} aria-hidden="true" />
          Download PNG
        </button>
      </div>
    </OutputCard>
  )
}

/** Triggers a browser download for a data URI. */
function saveFile(href, filename) {
  const link = document.createElement('a')
  link.href = href
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
}

/** Icon button used by the mind map toolbar — same muted style as the header. */
function ToolbarButton({ label, onClick, disabled, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      title={label}
      aria-label={label}
      className="control h-8 w-8"
    >
      {children}
    </button>
  )
}
