import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'



function makeGlowTexture() {
  const size = 256
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const context = canvas.getContext('2d')

  if (context) {
    const gradient = context.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2)
    gradient.addColorStop(0, 'rgba(150, 240, 120, 0.62)')
    gradient.addColorStop(0.34, 'rgba(95, 224, 192, 0.22)')
    gradient.addColorStop(1, 'rgba(5, 8, 6, 0)')
    context.fillStyle = gradient
    context.fillRect(0, 0, size, size)
  }

  const texture = new THREE.CanvasTexture(canvas)
  texture.colorSpace = THREE.SRGBColorSpace
  return texture
}

/**
 * Interactive "security core" built with Three.js:
 * a dark physical torus knot wrapped in a lime wireframe, held inside a mint
 * icosahedron cage with orbital rings, satellites and depth particles.
 */
export default function SecurityCore() {
  const hostRef = useRef<HTMLDivElement>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    const host = hostRef.current
    if (!host) return

    let renderer: THREE.WebGLRenderer
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance',
      })
    } catch {
      setFailed(true)
      return
    }

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches

    renderer.setClearColor(0x000000, 0)
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.12
    renderer.domElement.style.width = '100%'
    renderer.domElement.style.height = '100%'
    renderer.domElement.style.display = 'block'
    host.appendChild(renderer.domElement)

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100)
    camera.position.set(0, 0.05, 7.4)

    const root = new THREE.Group()
    root.rotation.set(0.06, -0.2, 0)
    scene.add(root)

    // Soft halo behind the core.
    const glowTexture = makeGlowTexture()
    const haloMaterial = new THREE.SpriteMaterial({
      map: glowTexture,
      transparent: true,
      opacity: 0.62,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    })
    const halo = new THREE.Sprite(haloMaterial)
    halo.scale.set(7.8, 7.8, 1)
    halo.position.set(0.15, 0, -2.4)
    root.add(halo)

    // Dark glossy knot + bright wireframe shell.
    const knot = new THREE.Group()
    root.add(knot)
    knot.rotation.x = 0.38

    const bodyMaterial = new THREE.MeshPhysicalMaterial({
      color: 0x0a1c14,
      metalness: 0.72,
      roughness: 0.24,
      clearcoat: 1,
      clearcoatRoughness: 0.2,
      emissive: 0x0a3b26,
      emissiveIntensity: 0.75,
    })
    const body = new THREE.Mesh(new THREE.TorusKnotGeometry(1.02, 0.29, 180, 28, 2, 3), bodyMaterial)
    knot.add(body)

    const wireMaterial = new THREE.MeshBasicMaterial({
      color: 0xb9f26b,
      wireframe: true,
      transparent: true,
      opacity: 0.4,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
    const wire = new THREE.Mesh(new THREE.TorusKnotGeometry(1.02, 0.29, 150, 14, 2, 3), wireMaterial)
    wire.scale.setScalar(1.014)
    knot.add(wire)

    const outerWireMaterial = new THREE.MeshBasicMaterial({
      color: 0x5fe0c0,
      wireframe: true,
      transparent: true,
      opacity: 0.11,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
    const outerWire = new THREE.Mesh(new THREE.TorusKnotGeometry(1.02, 0.29, 84, 8, 2, 3), outerWireMaterial)
    outerWire.scale.setScalar(1.045)
    knot.add(outerWire)

    // Icosahedron shield cage.
    const ico = new THREE.IcosahedronGeometry(2.12, 1)
    const cageGeometry = new THREE.EdgesGeometry(ico)
    ico.dispose()
    const cageMaterial = new THREE.LineBasicMaterial({
      color: 0x5fe0c0,
      transparent: true,
      opacity: 0.16,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
    const cage = new THREE.LineSegments(cageGeometry, cageMaterial)
    root.add(cage)
    cage.rotation.x = 0.3

    // Orbital rings.
    const ringLimeMaterial = new THREE.MeshBasicMaterial({
      color: 0xb9f26b,
      transparent: true,
      opacity: 0.42,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
    const ringMintMaterial = new THREE.MeshBasicMaterial({
      color: 0x5fe0c0,
      transparent: true,
      opacity: 0.3,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
    const ringWhiteMaterial = new THREE.MeshBasicMaterial({
      color: 0xe9f5e4,
      transparent: true,
      opacity: 0.14,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })

    const ringA = new THREE.Mesh(new THREE.TorusGeometry(2.3, 0.007, 8, 220), ringLimeMaterial)
    ringA.rotation.set(1.15, 0.2, 0.3)
    const ringB = new THREE.Mesh(new THREE.TorusGeometry(2.5, 0.005, 8, 220), ringMintMaterial)
    ringB.rotation.set(-1.0, -0.3, 0.6)
    const ringC = new THREE.Mesh(new THREE.TorusGeometry(1.86, 0.004, 8, 180), ringWhiteMaterial)
    ringC.rotation.set(0.65, 1.1, 0)
    root.add(ringA, ringB, ringC)

    // Two satellites travelling along the rings.
    const dotGeometry = new THREE.SphereGeometry(0.052, 16, 16)
    const satA = new THREE.Group()
    satA.rotation.set(1.15, 0.2, 0.3)
    const dotA = new THREE.Mesh(
      dotGeometry,
      new THREE.MeshBasicMaterial({ color: 0xd7ff9a, toneMapped: false }),
    )
    satA.add(dotA)
    root.add(satA)

    const satB = new THREE.Group()
    satB.rotation.set(-1.0, -0.3, 0.6)
    const dotB = new THREE.Mesh(
      dotGeometry,
      new THREE.MeshBasicMaterial({ color: 0x7af0d6, toneMapped: false }),
    )
    satB.add(dotB)
    root.add(satB)
    dotA.position.x = 2.3
    dotB.position.set(Math.cos(1.4) * 2.5, Math.sin(1.4) * 2.5, 0)

    // Depth particles.
    const particleCount = 280
    const positions = new Float32Array(particleCount * 3)
    const colors = new Float32Array(particleCount * 3)
    const limeColor = new THREE.Color(0xc2f67d)
    const mintColor = new THREE.Color(0x6fe6cf)

    for (let i = 0; i < particleCount; i += 1) {
      const radius = 2.7 + Math.random() * 1.9
      const theta = Math.random() * Math.PI * 2
      const phi = Math.acos(2 * Math.random() - 1)
      positions[i * 3] = radius * Math.sin(phi) * Math.cos(theta)
      positions[i * 3 + 1] = radius * Math.cos(phi) * 0.82
      positions[i * 3 + 2] = radius * Math.sin(phi) * Math.sin(theta) * 0.7 - 0.6

      const mix = Math.random()
      colors[i * 3] = limeColor.r + (mintColor.r - limeColor.r) * mix
      colors[i * 3 + 1] = limeColor.g + (mintColor.g - limeColor.g) * mix
      colors[i * 3 + 2] = limeColor.b + (mintColor.b - limeColor.b) * mix
    }

    const dustGeometry = new THREE.BufferGeometry()
    dustGeometry.setAttribute('position', new THREE.BufferAttribute(positions, 3))
    dustGeometry.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    const dustMaterial = new THREE.PointsMaterial({
      size: 0.038,
      vertexColors: true,
      transparent: true,
      opacity: 0.7,
      sizeAttenuation: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
    const dust = new THREE.Points(dustGeometry, dustMaterial)
    root.add(dust)

    // Lights.
    scene.add(new THREE.AmbientLight(0x9fe8c0, 1.15))
    const keyLight = new THREE.PointLight(0xd4ff8c, 120, 22, 2)
    keyLight.position.set(3.6, 2.8, 4.2)
    scene.add(keyLight)
    const fillLight = new THREE.PointLight(0x4be0c0, 90, 22, 2)
    fillLight.position.set(-4, -2.4, 3.2)
    scene.add(fillLight)
    const rimLight = new THREE.DirectionalLight(0xffffff, 1.3)
    rimLight.position.set(-1, 3.5, 5)
    scene.add(rimLight)

    const resize = () => {
      const width = host.clientWidth || 1
      const height = host.clientHeight || 1
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75))
      renderer.setSize(width, height, false)
      camera.aspect = width / height
      camera.fov = camera.aspect < 0.9 ? 48 : 40
      camera.updateProjectionMatrix()
      renderer.render(scene, camera)
    }

    const resizeObserver = new ResizeObserver(resize)
    resizeObserver.observe(host)
    resize()

    const pointer = { x: 0, y: 0 }
    const smooth = { x: 0, y: 0 }
    const onPointerMove = (event: PointerEvent) => {
      if (event.pointerType === 'touch') return
      pointer.x = (event.clientX / window.innerWidth) * 2 - 1
      pointer.y = (event.clientY / window.innerHeight) * 2 - 1
    }
    window.addEventListener('pointermove', onPointerMove, { passive: true })

    let visible = true
    const intersectionObserver = new IntersectionObserver(
      (entries) => {
        visible = entries[0]?.isIntersecting ?? true
      },
      { threshold: 0.01 },
    )
    intersectionObserver.observe(host)

    let frame = 0
    let elapsed = 0
    let last = performance.now()

    const render = (now: number) => {
      frame = requestAnimationFrame(render)
      const delta = Math.min((now - last) / 1000, 0.05)
      last = now
      if (!visible) return

      elapsed += delta
      const ease = Math.min(1, delta * 3.2)
      smooth.x += (pointer.x - smooth.x) * ease
      smooth.y += (pointer.y - smooth.y) * ease

      root.rotation.x = 0.06 + smooth.y * 0.2 + Math.sin(elapsed * 0.32) * 0.035
      root.rotation.y = smooth.x * 0.38 + Math.sin(elapsed * 0.24) * 0.08

      knot.rotation.y = elapsed * 0.22
      knot.rotation.x = 0.38 + Math.sin(elapsed * 0.35) * 0.1
      knot.scale.setScalar(1 + Math.sin(elapsed * 0.9) * 0.018)

      cage.rotation.y = -elapsed * 0.07
      cage.rotation.x = 0.3 + elapsed * 0.04

      ringA.rotation.z = 0.3 + elapsed * 0.06
      ringB.rotation.z = 0.6 - elapsed * 0.045
      ringC.rotation.z = elapsed * 0.035

      dotA.position.set(Math.cos(elapsed * 0.52) * 2.3, Math.sin(elapsed * 0.52) * 2.3, 0)
      dotB.position.set(Math.cos(-elapsed * 0.38 + 1.4) * 2.5, Math.sin(-elapsed * 0.38 + 1.4) * 2.5, 0)

      dust.rotation.y = elapsed * 0.028
      dust.rotation.x = Math.sin(elapsed * 0.15) * 0.06
      haloMaterial.opacity = 0.56 + Math.sin(elapsed * 0.8) * 0.08

      renderer.render(scene, camera)
    }

    if (!reduceMotion) {
      frame = requestAnimationFrame(render)
    }

    return () => {
      cancelAnimationFrame(frame)
      resizeObserver.disconnect()
      intersectionObserver.disconnect()
      window.removeEventListener('pointermove', onPointerMove)

      scene.traverse((object) => {
        if (
          object instanceof THREE.Mesh ||
          object instanceof THREE.Points ||
          object instanceof THREE.LineSegments ||
          object instanceof THREE.Sprite
        ) {
          object.geometry.dispose()
          const material = object.material
          if (Array.isArray(material)) material.forEach((item) => item.dispose())
          else material.dispose()
        }
      })
      glowTexture.dispose()
      renderer.dispose()
      renderer.forceContextLoss()
      if (renderer.domElement.parentNode === host) host.removeChild(renderer.domElement)
    }
  }, [])

  if (failed) return <img className="signal" src="/authosec-core.png" alt="" />
  return <div ref={hostRef} className="signal" aria-hidden="true" />
}
