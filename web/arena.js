// Арена: пол с сеткой и кольцами, светящийся борт, пыль в воздухе.
import * as THREE from 'three';

const floorVS = `varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`;
const floorFS = `
varying vec2 vP; uniform float uR; uniform float uTime;
float line(float v){ float w = fwidth(v); return 1.0 - min(abs(fract(v-0.5)-0.5)/max(w,1e-4), 1.0); }
void main(){
  float r = length(vP)/uR;
  float rings = line(r*4.0);
  vec2 g = vP/0.5; float grid = max(line(g.x), line(g.y));
  vec3 col = vec3(0.012,0.02,0.03) * (1.1 - 0.6*r);
  col += vec3(0.05,0.28,0.4) * (rings*0.35 + grid*0.12) * (1.0 - 0.5*r);
  col += vec3(0.02,0.14,0.22) * exp(-r*r*5.0);
  col += vec3(0.05,0.55,0.75) * smoothstep(0.92,1.0,r) * (0.7 + 0.2*sin(uTime*1.2));
  col *= 1.0 - smoothstep(0.995,1.0,r);
  gl_FragColor = vec4(col,1.0);
  #include <colorspace_fragment>
}`;

export function createArena(scene, R) {
  const root = new THREE.Group(); scene.add(root);

  const uniforms = { uR: { value: R }, uTime: { value: 0 } };
  const floor = new THREE.Mesh(new THREE.CircleGeometry(R, 96), new THREE.ShaderMaterial({ uniforms, vertexShader: floorVS, fragmentShader: floorFS }));
  floor.rotation.x = -Math.PI / 2; root.add(floor);

  // тёмная земля вокруг
  const ground = new THREE.Mesh(new THREE.CircleGeometry(40, 48), new THREE.MeshBasicMaterial({ color: 0x03050a }));
  ground.rotation.x = -Math.PI / 2; ground.position.y = -0.01; root.add(ground);

  // светящийся борт и полупрозрачная стенка
  const rim = new THREE.Mesh(new THREE.TorusGeometry(R, 0.012, 8, 160), new THREE.MeshBasicMaterial({ color: 0x35d4ff }));
  rim.rotation.x = Math.PI / 2; rim.position.y = 0.012; root.add(rim);
  const wall = new THREE.Mesh(
    new THREE.CylinderGeometry(R, R, 0.35, 96, 1, true),
    new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: `varying float vY; void main(){ vY = uv.y; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
      fragmentShader: `varying float vY; void main(){ float a = pow(vY,3.0)*0.0 + pow(1.0-vY,2.5)*0.22; gl_FragColor = vec4(vec3(0.1,0.7,0.95)*a, a); }`,
    }));
  wall.position.y = 0.175; root.add(wall);

  // подсветка: холодная слева, тёплая справа
  scene.add(new THREE.HemisphereLight(0x6fa8c8, 0x0a0d12, 0.9));
  const key = new THREE.DirectionalLight(0xdcefff, 2.2); key.position.set(1.5, 4, 2); scene.add(key);
  const l1 = new THREE.PointLight(0x2aa8ff, 12, 9); l1.position.set(-2.2, 1.0, -1.0); scene.add(l1);
  const l2 = new THREE.PointLight(0xff4d8d, 8, 9); l2.position.set(2.2, 1.0, 1.2); scene.add(l2);

  // пылинки
  const n = 260, p = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { const a = Math.random() * 6.283, r = Math.sqrt(Math.random()) * R * 1.3; p[i * 3] = Math.cos(a) * r; p[i * 3 + 1] = Math.random() * 3; p[i * 3 + 2] = Math.sin(a) * r; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
  const dust = new THREE.Points(g, new THREE.PointsMaterial({ color: 0x6fc8e8, size: 0.012, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false }));
  root.add(dust);

  return { update(t) { uniforms.uTime.value = t; dust.rotation.y = t * 0.01; } };
}
