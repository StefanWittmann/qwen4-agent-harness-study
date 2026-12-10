// Animierter Hintergrund des Kopfbereichs: eine Fläche über den ganzen Canvas, die Farbe rechnet der Shader.
import * as THREE from 'three';

const vertexShader = /* glsl */ `
  varying vec2 vUv;

  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

const fragmentShader = /* glsl */ `
  uniform float u_time;
  uniform vec2 uResolution;
  varying vec2 vUv;

  float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
  }

  float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x);
    float b = mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x);
    return mix(a, b, f.y);
  }

  float fbm(vec2 p) {
    float value = 0.0;
    float weight = 0.5;
    for (int i = 0; i < 5; i++) {
      value += weight * noise(p);
      p = p * 2.0 + vec2(3.1, 1.7);
      weight *= 0.5;
    }
    return value;
  }

  void main() {
    vec2 p = vUv;
    p.x *= uResolution.x / uResolution.y;
    float t = u_time * 0.25;

    vec2 warp = vec2(fbm(p * 2.0 + t), fbm(p * 2.0 - t + 4.0));
    float n = fbm(p * 3 + warp * 1.5 + t * 0.5);

    vec3 deep = vec3(0.04, 0.06, 0.16);
    vec3 mid = vec3(0.16, 0.25, 0.72);
    vec3 glow = vec3(0.35, 0.85, 0.92);
    vec3 color = mix(deep, mid, smoothstep(0.2, 0.7, n));
    color = mix(color, glow, smoothstep(0.6, 0.95, n) * 0.6);
    color *= 1.0 - 0.35 * length(vUv - 0.5);

    gl_FragColor = vec4(color, 1.0);
  }
`;

const canvas = document.querySelector('#hero-canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

const uniforms = {
  uTime: { value: 0 },
  uResolution: { value: new THREE.Vector2(1, 1) },
};
const scene = new THREE.Scene();
const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader })));

function resize() {
  const { clientWidth, clientHeight } = canvas.parentElement;
  renderer.setSize(clientWidth, clientHeight, false);
  uniforms.uResolution.value.set(clientWidth, clientHeight);
}
window.addEventListener('resize', resize);
resize();

function frame(now) {
  uniforms.uTime.value = now / 1000;
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
