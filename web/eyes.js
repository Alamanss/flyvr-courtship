// «Глаза самца»: вид из головы самца → гексагональная мозаика (~800 фасеток) → панель.
import * as THREE from 'three';

const hexFS = `
varying vec2 vUv; uniform sampler2D tDiffuse; uniform float uDensity;
const vec2 s = vec2(1.0, 1.7320508);
vec4 hexc(vec2 p){
  vec4 hC = floor(vec4(p, p - vec2(1.0, 0.5)) / s.xyxy) + 0.5;
  vec4 h = vec4(p - hC.xy*s, p - (hC.zw + 0.5)*s);
  return dot(h.xy,h.xy) < dot(h.zw,h.zw) ? vec4(h.xy, hC.xy) : vec4(h.zw, hC.zw + 0.5);
}
float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
void main(){
  vec2 p = vUv*uDensity; vec4 h = hexc(p);
  vec3 c = texture2D(tDiffuse, (p - h.xy)/uDensity).rgb;
  float d = length(h.xy);
  c *= (0.88 + 0.24*hash(h.zw)) * (1.0 - 0.7*smoothstep(0.40, 0.53, d));
  float r = length(vUv - 0.5)*2.0;
  c *= 1.0 - 0.45*r*r;
  c = mix(c, vec3(0.15,0.75,1.0), smoothstep(0.93,0.97,r)*0.9);
  gl_FragColor = vec4(c, smoothstep(1.0, 0.97, r));
  #include <colorspace_fragment>
}`;

export function createEyes(renderer, scene) {
  const rt = new THREE.WebGLRenderTarget(384, 384), hexRT = new THREE.WebGLRenderTarget(512, 512);
  const cam = new THREE.PerspectiveCamera(115, 1, 0.02, 40);
  const qScene = new THREE.Scene(), qCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  qScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: { tDiffuse: { value: rt.texture }, uDensity: { value: 42 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy,0.0,1.0); }', fragmentShader: hexFS,
  })));
  const showMat = new THREE.MeshBasicMaterial({ map: hexRT.texture, transparent: true, toneMapped: false, depthWrite: false });

  // панель внутри VR-сцены
  const vrPlane = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 0.4), showMat); vrPlane.visible = false;
  // HUD для десктопа
  const hudScene = new THREE.Scene(), hudCam = new THREE.OrthographicCamera(-1, 1, 1, -1, -1, 1);
  const hudPlane = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), showMat); hudScene.add(hudPlane);
  const HUD = 230;

  return {
    vrPlane, hudSize: HUD,
    layoutHud(w, h) {
      hudCam.left = -w / 2; hudCam.right = w / 2; hudCam.top = h / 2; hudCam.bottom = -h / 2; hudCam.updateProjectionMatrix();
      hudPlane.scale.set(HUD, HUD, 1); hudPlane.position.set(-w / 2 + 24 + HUD / 2, -h / 2 + 24 + HUD / 2 + 150, 0);
    },
    /** Рендер из головы самца (pos — мировая позиция головы, heading — рыскание модели) */
    render(pos, heading) {
      cam.position.copy(pos); cam.rotation.set(-0.12, heading, 0, 'YXZ');
      const xr = renderer.xr.enabled, ca = renderer.getClearAlpha();
      renderer.xr.enabled = false;
      renderer.setRenderTarget(rt); renderer.render(scene, cam);
      renderer.setClearAlpha(0); renderer.setRenderTarget(hexRT); renderer.render(qScene, qCam);
      renderer.setRenderTarget(null); renderer.setClearAlpha(ca); renderer.xr.enabled = xr;
    },
    renderHud() {
      renderer.autoClear = false; renderer.clearDepth(); renderer.render(hudScene, hudCam); renderer.autoClear = true;
    },
  };
}
