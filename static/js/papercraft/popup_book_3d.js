/* popup_book_3d.js — Native Real-Time 3D Pop-Up Book Engine for PepaGold Ebooks
 * Built with Three.js + xikhar/papercraft physics:
 *   - Dead-matte fibrous cardstock (paperkit-2d + custom wrap/colored-shadow Lambert shader)
 *   - 4-panel seamless V-Fold Accordion Pop-Up Stage (zero duplicated art, zero cut faces)
 *   - Real 240 Hz FlapSpring hinges (12% overshoot + 4.5 Hz paper latch quiver)
 *   - Physical 3D curved turning page leaf across the central spine + soft PaperSound foley
 * Zero videos, zero GIFs — 100% live native 3D WebGL.
 */
import * as THREE from "../vendor/three.module.min.js";
import { paperSheet, normalMap as sheetNormal } from "./paperkit-2d.js";
import { FlapSpring, Spring } from "./paper-motion.js";
import { PaperSound } from "./paper-sound.js";

const REDUCED_MOTION =
  typeof window !== "undefined" &&
  window.matchMedia &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const PAPER_LIGHT = {
  wrap: { value: 0.34 },
  leak: { value: new THREE.Color("#a86a38") },
  trans: { value: 0.2 },
  transTint: { value: new THREE.Color("#ffc285") },
};

const LAMBERT_PAPER_PARS = /* glsl */ `
varying vec3 vViewPosition;
uniform float uPaperWrap;
uniform vec3 uPaperLeak;
uniform float uPaperTrans;
uniform vec3 uPaperTransTint;
float gPaperShadow = 1.0;
struct LambertMaterial { vec3 diffuseColor; float specularStrength; };
void RE_Direct_Lambert(
  const in IncidentLight directLight,
  const in vec3 geometryPosition,
  const in vec3 geometryNormal,
  const in vec3 geometryViewDir,
  const in vec3 geometryClearcoatNormal,
  const in LambertMaterial material,
  inout ReflectedLight reflectedLight
) {
  float nl = dot( geometryNormal, directLight.direction );
  float front = saturate( ( nl + uPaperWrap ) / ( 1.0 + uPaperWrap ) );
  vec3 irradiance = front * directLight.color * mix( uPaperLeak, vec3( 1.0 ), gPaperShadow );
  float back = saturate( ( -nl + 0.12 ) / 1.12 );
  irradiance += back * uPaperTrans * uPaperTransTint * directLight.color * gPaperShadow;
  reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
  gPaperShadow = 1.0;
}
void RE_IndirectDiffuse_Lambert(
  const in vec3 irradiance,
  const in vec3 geometryPosition,
  const in vec3 geometryNormal,
  const in vec3 geometryViewDir,
  const in vec3 geometryClearcoatNormal,
  const in LambertMaterial material,
  inout ReflectedLight reflectedLight
) {
  reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct RE_Direct_Lambert
#define RE_IndirectDiffuse RE_IndirectDiffuse_Lambert
`;

let cachedLightsChunk = null;
function getPaperLightsChunk() {
  if (cachedLightsChunk !== null) return cachedLightsChunk;
  const src = THREE.ShaderChunk.lights_fragment_begin;
  const key = "directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ]";
  const at = src.indexOf(key);
  if (at < 0) {
    cachedLightsChunk = src;
    return src;
  }
  const end = src.indexOf(";", at) + 1;
  const call = src.slice(at + "directLight.color *= ".length, end);
  cachedLightsChunk = src.slice(0, at) + "gPaperShadow = " + call + "\n" + src.slice(end);
  return cachedLightsChunk;
}

function createPaperMaterial({
  color = "#ffffff",
  map = null,
  normalMap = null,
  normalScale = 0.36,
  side = THREE.FrontSide,
} = {}) {
  const mat = new THREE.MeshLambertMaterial({ color, map, normalMap, side });
  if (normalMap) mat.normalScale.set(normalScale, normalScale);
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uPaperWrap = PAPER_LIGHT.wrap;
    shader.uniforms.uPaperLeak = PAPER_LIGHT.leak;
    shader.uniforms.uPaperTrans = PAPER_LIGHT.trans;
    shader.uniforms.uPaperTransTint = PAPER_LIGHT.transTint;
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <lights_lambert_pars_fragment>", LAMBERT_PAPER_PARS)
      .replace("#include <lights_fragment_begin>", getPaperLightsChunk());
  };
  mat.customProgramCacheKey = () => "pg-paper-matte";
  return mat;
}

/**
 * Builds an extruded cardstock panel anchored at its bottom fold crease (y = 0)
 * and horizontally from x = xMin to x = xMax so adjoining panels meet seamlessly along fold lines.
 */
function makePanelCard(width, height, thickness, { pivotX = 0, roundLeft = false, roundRight = false } = {}, frontMat, sideMat, backMat) {
  const x0 = -pivotX;
  const x1 = width - pivotX;
  const r = 0.26;
  const s = new THREE.Shape();
  s.moveTo(x0, 0);
  s.lineTo(x1, 0);
  if (roundRight) {
    s.lineTo(x1, height - r);
    s.quadraticCurveTo(x1, height, x1 - r, height);
  } else {
    s.lineTo(x1, height);
  }
  if (roundLeft) {
    s.lineTo(x0 + r, height);
    s.quadraticCurveTo(x0, height, x0, height - r);
  } else {
    s.lineTo(x0, height);
  }
  s.lineTo(x0, 0);

  const geo = new THREE.ExtrudeGeometry(s, {
    depth: thickness,
    bevelEnabled: false,
    curveSegments: 14,
  });
  geo.translate(0, 0, -thickness / 2);

  const pos = geo.attributes.position;
  const uv = geo.attributes.uv;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    if (Math.abs(Math.abs(z) - thickness / 2) < 0.002) {
      const u = (x - x0) / width;
      const v = y / height;
      uv.setXY(i, z > 0 ? u : 1 - u, v);
    }
  }
  uv.needsUpdate = true;

  const lids = geo.groups.find((g) => g.materialIndex === 0);
  const sides = geo.groups.find((g) => g.materialIndex === 1);
  if (lids && sides) {
    geo.clearGroups();
    geo.addGroup(lids.start, lids.count / 2, 2);
    geo.addGroup(lids.start + lids.count / 2, lids.count / 2, 0);
    geo.addGroup(sides.start, sides.count, 1);
  }

  const mesh = new THREE.Mesh(geo, [frontMat, sideMat, backMat]);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

/** Prints a seamless panel slice onto fibrous cardstock with fold contact shadow & cut-edge rim. */
function printPanelTexture(img, paperCanvas, crop, { foldLeft = false, foldRight = false } = {}) {
  const cw = Math.max(360, Math.round(1080 * crop.w));
  const ch = Math.max(360, Math.round(cw * (crop.h * img.naturalHeight) / (crop.w * img.naturalWidth)));
  const c = document.createElement("canvas");
  c.width = cw;
  c.height = ch;
  const g = c.getContext("2d");

  g.fillStyle = "#f4ecdc";
  g.fillRect(0, 0, cw, ch);

  const sx = Math.round(crop.x * img.naturalWidth);
  const sy = Math.round(crop.y * img.naturalHeight);
  const sw = Math.round(crop.w * img.naturalWidth);
  const sh = Math.round(crop.h * img.naturalHeight);
  g.drawImage(img, sx, sy, sw, sh, 0, 0, cw, ch);

  // Subtle ink-on-cardstock fibre tooth
  g.save();
  g.globalCompositeOperation = "multiply";
  g.globalAlpha = 0.14;
  g.drawImage(paperCanvas, 0, 0, cw, ch);
  g.restore();

  // Warm contact darkening at the base fold crease
  const baseGr = g.createLinearGradient(0, ch, 0, ch * 0.85);
  baseGr.addColorStop(0, "rgba(62, 36, 16, 0.2)");
  baseGr.addColorStop(1, "rgba(62, 36, 16, 0)");
  g.fillStyle = baseGr;
  g.fillRect(0, ch * 0.84, cw, ch * 0.16);

  // Subtle vertical crease shading where adjoining panels fold together
  if (foldLeft) {
    const fl = g.createLinearGradient(0, 0, cw * 0.08, 0);
    fl.addColorStop(0, "rgba(56, 34, 16, 0.22)");
    fl.addColorStop(1, "rgba(56, 34, 16, 0)");
    g.fillStyle = fl;
    g.fillRect(0, 0, cw * 0.08, ch);
  }
  if (foldRight) {
    const fr = g.createLinearGradient(cw, 0, cw * 0.92, 0);
    fr.addColorStop(0, "rgba(56, 34, 16, 0.22)");
    fr.addColorStop(1, "rgba(56, 34, 16, 0)");
    g.fillStyle = fr;
    g.fillRect(cw * 0.92, 0, cw * 0.08, ch);
  }

  // Papercraft cut-edge dark line + lit-side pale rim ONLY on true cut edges (never on folds!)
  g.save();
  g.strokeStyle = "rgba(58, 38, 22, 0.42)";
  g.lineWidth = 4;
  g.beginPath();
  // Top cut edge
  g.moveTo(0, 2);
  g.lineTo(cw, 2);
  if (!foldLeft) {
    g.moveTo(2, 0);
    g.lineTo(2, ch);
  }
  if (!foldRight) {
    g.moveTo(cw - 2, 0);
    g.lineTo(cw - 2, ch);
  }
  g.stroke();

  // Pale cardstock highlight just inside top lit cut edge
  g.strokeStyle = "rgba(255, 249, 236, 0.55)";
  g.lineWidth = 2.5;
  g.beginPath();
  g.moveTo(foldLeft ? 0 : 5, 5);
  g.lineTo(foldRight ? cw : cw - 5, 5);
  g.stroke();
  g.restore();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

/** Prints the open double-page cream cardstock spread with book margin rules, warm spine crease & page number. */
function printSpreadGroundTexture(paperCanvas, pageNum, totalPages) {
  const cw = 1024;
  const ch = 600;
  const c = document.createElement("canvas");
  c.width = cw;
  c.height = ch;
  const g = c.getContext("2d");

  g.drawImage(paperCanvas, 0, 0, cw, ch);

  // Subtle decorative double storybook frame rule printed on left and right open pages
  g.strokeStyle = "rgba(128, 94, 58, 0.22)";
  g.lineWidth = 2;
  g.strokeRect(24, 24, cw * 0.46 - 24, ch - 48);
  g.strokeRect(cw * 0.54, 24, cw * 0.46 - 24, ch - 48);

  // Authentic central book spine valley shadow
  const spine = g.createLinearGradient(cw * 0.43, 0, cw * 0.57, 0);
  spine.addColorStop(0, "rgba(68, 42, 20, 0)");
  spine.addColorStop(0.45, "rgba(68, 42, 20, 0.16)");
  spine.addColorStop(0.5, "rgba(48, 28, 12, 0.34)");
  spine.addColorStop(0.55, "rgba(68, 42, 20, 0.16)");
  spine.addColorStop(1, "rgba(68, 42, 20, 0)");
  g.fillStyle = spine;
  g.fillRect(cw * 0.43, 0, cw * 0.14, ch);

  // Printed page number in bottom right corner
  g.fillStyle = "rgba(86, 62, 40, 0.68)";
  g.font = "600 19px Georgia, serif";
  g.textAlign = "right";
  g.fillText(`${pageNum} / ${totalPages}`, cw - 38, ch - 34);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

/** Curved open double-page cardstock geometry with spine valley and gentle page arch. */
function makeCurvedSpreadGeometry(width, depth) {
  const geo = new THREE.PlaneGeometry(width, depth, 42, 8);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  const hw = width / 2;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const nx = Math.abs(x) / hw;
    const arch = Math.sin(Math.pow(nx, 0.72) * Math.PI) * 0.22 - (1 - Math.min(1, nx * 4)) * 0.07;
    pos.setY(i, arch);
  }
  geo.computeVertexNormals();
  return geo;
}

/** Physical 3D turning leaf hinged at spine x=0 that bends realistically as it sweeps 0..PI. */
function makeTurningLeaf(halfW, depth, frontMat, backMat) {
  const geo = new THREE.PlaneGeometry(halfW, depth, 24, 6);
  geo.rotateX(-Math.PI / 2);
  geo.translate(halfW / 2, 0, 0);

  const basePos = new Float32Array(geo.attributes.position.array);
  const group = new THREE.Group();

  const topMesh = new THREE.Mesh(geo, frontMat);
  topMesh.castShadow = true;
  topMesh.receiveShadow = true;

  const backGeo = geo.clone();
  const backMesh = new THREE.Mesh(backGeo, backMat);
  backMesh.position.y = -0.014;
  backMesh.receiveShadow = true;

  group.add(topMesh, backMesh);
  group.visible = false;

  function setTurn(p) {
    const t = Math.max(0, Math.min(1, p));
    const angle = t * Math.PI;
    const curlAmp = Math.sin(angle) * 0.65;
    const pos = geo.attributes.position;
    const bPos = backGeo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const bx = basePos[i * 3];
      const bz = basePos[i * 3 + 2];
      const u = bx / halfW;
      const bend = Math.sin(u * Math.PI) * curlAmp;
      const rx = bx * Math.cos(angle) - bend * Math.sin(angle);
      const ry = bx * Math.sin(angle) + bend * Math.cos(angle) + 0.1 + Math.sin(u * Math.PI) * 0.12 * (1 - Math.sin(angle));
      pos.setXYZ(i, rx, ry, bz);
      bPos.setXYZ(i, rx, ry - 0.014 * Math.cos(angle), bz);
    }
    pos.needsUpdate = true;
    bPos.needsUpdate = true;
    geo.computeVertexNormals();
    backGeo.computeVertexNormals();
  }

  return { group, setTurn };
}

class PopUpBookEngine {
  constructor(mountEl, scenesData, options) {
    this.mountEl = mountEl;
    this.scenesData = scenesData;
    this.totalPages = scenesData.length;
    this.onPageChange = options.onPageChange || (() => {});
    this.onReachEnd = options.onReachEnd || (() => {});
    this.currentIdx = 0;
    this.isTurning = false;
    this.disposed = false;
    this.texCache = new Map();
    this.imgCache = new Map();

    // Soft paper foley from xikhar/papercraft
    this.sfx = new PaperSound({ preset: "soft", gain: 0.72 });
    const unlock = () => this.sfx.unlock();
    window.addEventListener("pointerdown", unlock, { once: true });
    window.addEventListener("keydown", unlock, { once: true });

    this._initRenderer();
    this._initSceneAndLights();
    this._initBookChassis();
    this._initPopUpAccordion();
    this._initInteraction();
    this._syncLampTheme();

    this.lampObserver = new MutationObserver(() => this._syncLampTheme());
    this.lampObserver.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-lamp"],
    });

    this._loadSceneIntoStage(0, true);
    this._preloadAll();
    this._startLoop();
  }

  _initRenderer() {
    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: "high-performance",
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.06;

    this.mountEl.innerHTML = "";
    this.mountEl.appendChild(this.renderer.domElement);

    const w = this.mountEl.clientWidth || 960;
    const h = this.mountEl.clientHeight || 560;
    this.renderer.setSize(w, h, false);

    // Long macro lens framed squarely on the open standing pop-up book
    this.camera = new THREE.PerspectiveCamera(28, w / h, 0.5, 90);
    this.camTarget = new THREE.Vector3(0, 1.68, -0.25);
    this.camYaw = new Spring({ value: 0, hz: 2.2, zeta: 0.88 });
    this.camPitch = new Spring({ value: 0, hz: 2.2, zeta: 0.88 });
    this._updateCameraPosition();

    this.resizeObs = new ResizeObserver(() => {
      const rw = this.mountEl.clientWidth || 960;
      const rh = this.mountEl.clientHeight || 560;
      this.camera.aspect = rw / rh;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(rw, rh, false);
      this._updateCameraPosition();
    });
    this.resizeObs.observe(this.mountEl);
  }

  _initSceneAndLights() {
    this.scene = new THREE.Scene();

    this.paperSheetCanvas = paperSheet({
      size: 512,
      color: "#f5eee0",
      seed: 19,
      fibres: 0.85,
      mottle: 0.05,
      grain: 0.03,
      tooth: 0.055,
    });
    this.paperNormalTex = new THREE.CanvasTexture(sheetNormal(this.paperSheetCanvas, 2.0));
    this.paperNormalTex.wrapS = this.paperNormalTex.wrapT = THREE.RepeatWrapping;

    this.paperAlbedoTex = new THREE.CanvasTexture(this.paperSheetCanvas);
    this.paperAlbedoTex.colorSpace = THREE.SRGBColorSpace;
    this.paperAlbedoTex.wrapS = this.paperAlbedoTex.wrapT = THREE.RepeatWrapping;

    // Warm key from upper left-front casting soft colored shadows across the open book
    this.keyLight = new THREE.DirectionalLight("#ffe6c0", 2.35);
    this.keyLight.position.set(-7.5, 11.2, 8.8);
    this.keyLight.castShadow = true;
    this.keyLight.shadow.mapSize.set(2048, 2048);
    this.keyLight.shadow.camera.near = 2;
    this.keyLight.shadow.camera.far = 36;
    const ext = 8.4;
    this.keyLight.shadow.camera.left = -ext;
    this.keyLight.shadow.camera.right = ext;
    this.keyLight.shadow.camera.top = ext;
    this.keyLight.shadow.camera.bottom = -ext;
    this.keyLight.shadow.bias = -0.0005;
    this.keyLight.shadow.normalBias = 0.024;
    this.scene.add(this.keyLight);

    this.fillLight = new THREE.DirectionalLight("#fff2de", 0.82);
    this.fillLight.position.set(6.0, 6.4, 12.2);
    this.scene.add(this.fillLight);

    this.hemiLight = new THREE.HemisphereLight("#fff8eb", "#c4aa88", 0.58);
    this.scene.add(this.hemiLight);
  }

  _initBookChassis() {
    this.bookGroup = new THREE.Group();
    this.scene.add(this.bookGroup);

    const spreadW = 11.4;
    const spreadD = 6.4;

    const deskMat = new THREE.ShadowMaterial({ opacity: 0.22, color: "#4d2f14" });
    this.deskShadowMat = deskMat;
    const desk = new THREE.Mesh(new THREE.PlaneGeometry(34, 24), deskMat);
    desk.rotation.x = -Math.PI / 2;
    desk.position.y = -0.34;
    desk.receiveShadow = true;
    this.bookGroup.add(desk);

    // Hardcover linen binding
    const coverMat = createPaperMaterial({
      color: "#173c4c",
      normalMap: this.paperNormalTex,
      normalScale: 0.42,
    });
    const coverGoldMat = createPaperMaterial({
      color: "#c79a4b",
      normalMap: this.paperNormalTex,
      normalScale: 0.2,
    });

    const board = new THREE.Mesh(new THREE.BoxGeometry(spreadW + 0.66, 0.16, spreadD + 0.54), coverMat);
    board.position.set(0, -0.25, 0);
    board.castShadow = true;
    board.receiveShadow = true;
    this.bookGroup.add(board);

    const spineStrip = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.17, spreadD + 0.56), coverGoldMat);
    spineStrip.position.set(0, -0.248, 0);
    this.bookGroup.add(spineStrip);

    // Stacked ivory paper blocks on left and right sides
    const stackMat = createPaperMaterial({
      color: "#e8dcc4",
      normalMap: this.paperNormalTex,
      normalScale: 0.28,
    });
    const leftBlock = new THREE.Mesh(new THREE.BoxGeometry(spreadW / 2 - 0.08, 0.22, spreadD - 0.06), stackMat);
    leftBlock.position.set(-spreadW / 4 - 0.02, -0.07, 0);
    leftBlock.castShadow = true;
    leftBlock.receiveShadow = true;

    const rightBlock = new THREE.Mesh(new THREE.BoxGeometry(spreadW / 2 - 0.08, 0.22, spreadD - 0.06), stackMat);
    rightBlock.position.set(spreadW / 4 + 0.02, -0.07, 0);
    rightBlock.castShadow = true;
    rightBlock.receiveShadow = true;
    this.bookGroup.add(leftBlock, rightBlock);

    // Open double-page curved cardstock spread
    this.spreadMat = createPaperMaterial({
      color: "#ffffff",
      map: this.paperAlbedoTex,
      normalMap: this.paperNormalTex,
      normalScale: 0.4,
    });
    this.spreadMesh = new THREE.Mesh(makeCurvedSpreadGeometry(spreadW, spreadD), this.spreadMat);
    this.spreadMesh.position.y = 0.05;
    this.spreadMesh.receiveShadow = true;
    this.bookGroup.add(this.spreadMesh);

    // Physical 3D turning leaf
    const leafFrontMat = createPaperMaterial({
      color: "#f8f1e3",
      map: this.paperAlbedoTex,
      normalMap: this.paperNormalTex,
      normalScale: 0.42,
      side: THREE.FrontSide,
    });
    const leafBackMat = createPaperMaterial({
      color: "#efe5d1",
      map: this.paperAlbedoTex,
      normalMap: this.paperNormalTex,
      normalScale: 0.42,
      side: THREE.BackSide,
    });
    this.turningLeaf = makeTurningLeaf(spreadW / 2 - 0.02, spreadD - 0.04, leafFrontMat, leafBackMat);
    this.bookGroup.add(this.turningLeaf.group);
  }

  /**
   * Builds a seamless 4-Panel V-Fold Accordion Pop-Up Stage standing upright out of the open book:
   *   [ wingL (0..22%) ] —fold— [ centerL (22..50%) ] —spine V-fold— [ centerR (50..78%) ] —fold— [ wingR (78..100%) ]
   * Every panel is extruded matte cardstock (thickness 0.075) hinged along its bottom base crease.
   * Zero overlap, zero duplicated heads/elements, real 3D wrap-around depth and cast shadows!
   */
  _initPopUpAccordion() {
    this.stageGroup = new THREE.Group();
    this.bookGroup.add(this.stageGroup);

    const cardThick = 0.074;
    const panelH = 4.95;
    const centerW = 2.86; // each center half = 28% of image width
    const wingW = 2.24;   // each outer wing = 22% of image width
    const vAngle = 0.14;  // ~8 deg gentle V-fold at central book spine
    const wAngle = 0.52;  // ~30 deg dramatic forward-angled pop-up theater wings!

    // Exact world coordinates where the outer edges of centerL & centerR meet wingL & wingR
    const spineZ = -1.15;
    const joinX = centerW * Math.cos(vAngle);
    const joinZ = spineZ + centerW * Math.sin(vAngle);

    const sideMat = createPaperMaterial({
      color: "#dfd0b4",
      normalMap: this.paperNormalTex,
      normalScale: 0.2,
    });
    const backMat = createPaperMaterial({
      color: "#eadcc3",
      map: this.paperAlbedoTex,
      normalMap: this.paperNormalTex,
      normalScale: 0.35,
    });

    const createPanel = (cfg) => {
      const mat = createPaperMaterial({
        color: "#ffffff",
        map: this.paperAlbedoTex,
        normalMap: this.paperNormalTex,
        normalScale: 0.34,
      });
      const mesh = makePanelCard(
        cfg.w,
        cfg.h,
        cardThick,
        { pivotX: cfg.pivotX, roundLeft: cfg.roundLeft, roundRight: cfg.roundRight },
        mat,
        sideMat,
        backMat
      );

      const pivot = new THREE.Group();
      pivot.position.set(cfg.x, cfg.y, cfg.z);
      pivot.rotation.y = cfg.yaw;
      pivot.add(mesh);
      this.stageGroup.add(pivot);

      const spring = new FlapSpring({ p: 0, size: cfg.size });
      const panel = {
        id: cfg.id,
        crop: cfg.crop,
        foldLeft: cfg.foldLeft,
        foldRight: cfg.foldRight,
        pivot,
        mat,
        spring,
        openDelay: cfg.openDelay,
        closeDelay: cfg.closeDelay,
        restTilt: 0.05, // Stands proudly upright (~87 deg from page)
        flatAngle: -Math.PI / 2 + 0.02,
        delayTimer: 0,
        pendingTarget: 0,
      };
      pivot.rotation.x = panel.flatAngle;
      return panel;
    };

    this.pieces = [
      // Center-Left panel: anchored at spine (x=0), extends left (-centerW..0)
      createPanel({
        id: "centerL",
        w: centerW,
        h: panelH,
        pivotX: centerW,
        x: 0,
        y: 0.14,
        z: spineZ,
        yaw: vAngle,
        roundLeft: false,
        roundRight: false,
        foldLeft: true,
        foldRight: true,
        size: 0.54,
        openDelay: 0.02,
        closeDelay: 0.06,
        crop: { x: 0.22, y: 0.0, w: 0.28, h: 0.99 },
      }),
      // Center-Right panel: anchored at spine (x=0), extends right (0..+centerW)
      createPanel({
        id: "centerR",
        w: centerW,
        h: panelH,
        pivotX: 0,
        x: 0,
        y: 0.14,
        z: spineZ,
        yaw: -vAngle,
        roundLeft: false,
        roundRight: false,
        foldLeft: true,
        foldRight: true,
        size: 0.54,
        openDelay: 0.04,
        closeDelay: 0.06,
        crop: { x: 0.5, y: 0.0, w: 0.28, h: 0.99 },
      }),
      // Left Folding Wing: meets centerL outer edge cleanly, angles forward +32 deg toward reader!
      createPanel({
        id: "wingL",
        w: wingW,
        h: panelH,
        pivotX: wingW,
        x: -joinX,
        y: 0.18,
        z: joinZ,
        yaw: wAngle,
        roundLeft: true,
        roundRight: false,
        foldLeft: false,
        foldRight: true,
        size: 0.42,
        openDelay: 0.1,
        closeDelay: 0.0,
        crop: { x: 0.0, y: 0.0, w: 0.22, h: 0.99 },
      }),
      // Right Folding Wing: meets centerR outer edge cleanly, angles forward -32 deg toward reader!
      createPanel({
        id: "wingR",
        w: wingW,
        h: panelH,
        pivotX: 0,
        x: joinX,
        y: 0.18,
        z: joinZ,
        yaw: -wAngle,
        roundLeft: false,
        roundRight: true,
        foldLeft: true,
        foldRight: false,
        size: 0.42,
        openDelay: 0.12,
        closeDelay: 0.0,
        crop: { x: 0.78, y: 0.0, w: 0.22, h: 0.99 },
      }),
    ];
  }

  _initInteraction() {
    const el = this.renderer.domElement;
    el.style.touchAction = "pan-y";

    // Calm subtle mouse parallax showing off the real 3D wrap-around fold & moving shadows
    el.addEventListener("pointermove", (e) => {
      if (REDUCED_MOTION) return;
      const rect = el.getBoundingClientRect();
      const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const ny = ((e.clientY - rect.top) / rect.height) * 2 - 1;
      this.camYaw.set(Math.max(-1, Math.min(1, nx)) * 0.22);
      this.camPitch.set(Math.max(-1, Math.min(1, ny)) * 0.07);
    });

    el.addEventListener("pointerleave", () => {
      this.camYaw.set(0);
      this.camPitch.set(0);
    });

    // Horizontal swipe on mobile turns the physical 3D book page
    let startX = 0;
    let startY = 0;
    el.addEventListener("touchstart", (e) => {
      if (e.touches.length === 1) {
        startX = e.touches[0].clientX;
        startY = e.touches[0].clientY;
      }
    }, { passive: true });

    el.addEventListener("touchend", (e) => {
      if (e.changedTouches.length !== 1) return;
      const dx = e.changedTouches[0].clientX - startX;
      const dy = e.changedTouches[0].clientY - startY;
      if (Math.abs(dx) > 46 && Math.abs(dx) > Math.abs(dy) * 1.25) {
        if (dx < 0) this.next();
        else this.prev();
      }
    }, { passive: true });
  }

  _syncLampTheme() {
    const isNight = document.documentElement.getAttribute("data-lamp") === "night";
    if (isNight) {
      this.keyLight.color.set("#ffbc73");
      this.keyLight.intensity = 2.15;
      this.fillLight.color.set("#728bba");
      this.fillLight.intensity = 0.65;
      this.hemiLight.color.set("#8da5cf");
      this.hemiLight.groundColor.set("#261d17");
      this.hemiLight.intensity = 0.54;
      PAPER_LIGHT.wrap.value = 0.42;
      PAPER_LIGHT.leak.value.set("#223254");
      PAPER_LIGHT.trans.value = 0.14;
      PAPER_LIGHT.transTint.value.set("#ff9b52");
      this.deskShadowMat.opacity = 0.42;
      this.deskShadowMat.color.set("#0a101d");
    } else {
      this.keyLight.color.set("#ffe6c0");
      this.keyLight.intensity = 2.38;
      this.fillLight.color.set("#fff2de");
      this.fillLight.intensity = 0.84;
      this.hemiLight.color.set("#fff8eb");
      this.hemiLight.groundColor.set("#c4aa88");
      this.hemiLight.intensity = 0.58;
      PAPER_LIGHT.wrap.value = 0.34;
      PAPER_LIGHT.leak.value.set("#a86a38");
      PAPER_LIGHT.trans.value = 0.2;
      PAPER_LIGHT.transTint.value.set("#ffc285");
      this.deskShadowMat.opacity = 0.22;
      this.deskShadowMat.color.set("#4d2f14");
    }
  }

  _loadImage(url) {
    if (this.imgCache.has(url)) return this.imgCache.get(url);
    const p = new Promise((resolve, reject) => {
      const im = new Image();
      im.decoding = "async";
      im.onload = () => resolve(im);
      im.onerror = reject;
      im.src = url;
    });
    this.imgCache.set(url, p);
    return p;
  }

  async _getSceneTextures(idx) {
    if (this.texCache.has(idx)) return this.texCache.get(idx);
    const data = this.scenesData[idx];
    const img = await this._loadImage(data.image);
    const slices = {};
    for (const p of this.pieces) {
      const tex = printPanelTexture(img, this.paperSheetCanvas, p.crop, {
        foldLeft: p.foldLeft,
        foldRight: p.foldRight,
      });
      // Pre-upload to GPU immediately so mid-turn swap has ZERO frame hitch on desktop PCs
      if (this.renderer && typeof this.renderer.initTexture === "function") {
        this.renderer.initTexture(tex);
      }
      slices[p.id] = tex;
    }
    const groundTex = printSpreadGroundTexture(this.paperSheetCanvas, idx + 1, this.totalPages);
    if (this.renderer && typeof this.renderer.initTexture === "function") {
      this.renderer.initTexture(groundTex);
    }
    const bundle = { slices, groundTex };
    this.texCache.set(idx, bundle);
    return bundle;
  }

  _preloadAll() {
    this.scenesData.forEach((_, i) => {
      if (i !== 0) {
        setTimeout(() => {
          this._getSceneTextures(i).catch(() => {});
        }, 220 * i);
      }
    });
  }

  _applyTextureBundle(bundle) {
    this.spreadMat.map = bundle.groundTex;
    this.spreadMat.needsUpdate = true;
    for (const p of this.pieces) {
      p.mat.map = bundle.slices[p.id];
      p.mat.needsUpdate = true;
    }
  }

  _setPiecesOpen(targetOpen, instant = false) {
    for (const p of this.pieces) {
      p.pendingTarget = targetOpen;
      if (instant || REDUCED_MOTION) {
        p.delayTimer = 0;
        p.spring.reset(targetOpen);
        p.pivot.rotation.x = targetOpen ? p.restTilt : p.flatAngle;
      } else {
        p.delayTimer = targetOpen ? p.openDelay : p.closeDelay;
        if (p.delayTimer === 0) {
          p.spring.set(targetOpen);
        }
      }
    }
  }

  async _loadSceneIntoStage(idx, animateOpen) {
    try {
      const bundle = await this._getSceneTextures(idx);
      if (this.disposed) return;
      this._applyTextureBundle(bundle);
      this.currentIdx = idx;
      this.onPageChange(idx);
      if (animateOpen && !REDUCED_MOTION) {
        this._setPiecesOpen(0, true);
        setTimeout(() => {
          if (!this.disposed) this._setPiecesOpen(1, false);
        }, 60);
      } else {
        this._setPiecesOpen(1, true);
      }
    } catch (err) {
      console.error("[popup-book-3d] failed to load scene", idx, err);
    }
  }

  async goTo(targetIdx) {
    if (this.isTurning) return;
    if (targetIdx >= this.totalPages) {
      this.onReachEnd();
      return;
    }
    const clamped = Math.max(0, Math.min(this.totalPages - 1, targetIdx));
    if (clamped === this.currentIdx) return;

    this.isTurning = true;
    const forward = clamped > this.currentIdx;
    const bundlePromise = this._getSceneTextures(clamped);

    // Phase A: Fold current pop-up panels smoothly flat onto the open page
    this._setPiecesOpen(0, false);
    try {
      this.sfx.flap({ size: 0.65, up: false, pan: forward ? 0.15 : -0.15 });
    } catch (_) {}

    await new Promise((r) => setTimeout(r, 340));
    const nextBundle = await bundlePromise;
    if (this.disposed) return;

    // Phase B: Physical 3D curved cardstock leaf sweeps 180 deg across the spine
    this.turningLeaf.setTurn(forward ? 0 : 1);
    this.turningLeaf.group.visible = true;
    try {
      this.sfx.flap({ size: 0.85, up: true, pan: forward ? 0.25 : -0.25 });
    } catch (_) {}

    const turnDuration = 660;
    const t0 = performance.now();
    let swapped = false;

    await new Promise((resolve) => {
      const tickTurn = (now) => {
        if (this.disposed) return resolve();
        const raw = Math.min(1, (now - t0) / turnDuration);
        const eased = raw < 0.5
          ? 4 * raw * raw * raw
          : 1 - Math.pow(-2 * raw + 2, 3) / 2;
        const p = forward ? eased : 1 - eased;
        this.turningLeaf.setTurn(p);

        if (!swapped && raw >= 0.5) {
          swapped = true;
          this._applyTextureBundle(nextBundle);
          this.currentIdx = clamped;
          this.onPageChange(clamped);
        }

        if (raw < 1) {
          requestAnimationFrame(tickTurn);
        } else {
          this.turningLeaf.group.visible = false;
          resolve();
        }
      };
      requestAnimationFrame(tickTurn);
    });

    if (this.disposed) return;

    // Phase C: Unfold the new page's 4 accordion panels with authentic FlapSpring bounce!
    this._setPiecesOpen(1, false);
    try {
      this.sfx.flap({ size: 0.72, up: true, pan: 0 });
    } catch (_) {}

    await new Promise((r) => setTimeout(r, 260));
    this.isTurning = false;
  }

  next() {
    return this.goTo(this.currentIdx + 1);
  }

  prev() {
    if (this.currentIdx > 0) return this.goTo(this.currentIdx - 1);
  }

  _updateCameraPosition() {
    // Aspect-adaptive distance guarantees the entire open book + 4 standing panels NEVER clip
    const aspect = this.camera ? this.camera.aspect : 1.7;
    const aspectBoost = aspect < 1.55 ? 1.55 / Math.max(1.05, aspect) : 1.0;
    const dist = 16.4 * aspectBoost;
    const basePitch = (24 * Math.PI) / 180;
    const pitch = basePitch + this.camPitch.x;
    const yaw = this.camYaw.x;
    const horiz = dist * Math.cos(pitch);
    this.camera.position.set(
      this.camTarget.x + Math.sin(yaw) * horiz,
      this.camTarget.y + Math.sin(pitch) * dist,
      this.camTarget.z + Math.cos(yaw) * horiz
    );
    this.camera.lookAt(this.camTarget);
  }

  _startLoop() {
    let last = performance.now();
    const loop = (now) => {
      if (this.disposed) return;
      requestAnimationFrame(loop);
      const dt = Math.min(0.05, Math.max(0, (now - last) / 1000));
      last = now;

      this.camYaw.step(dt);
      this.camPitch.step(dt);
      this._updateCameraPosition();

      for (const p of this.pieces) {
        if (p.delayTimer > 0) {
          p.delayTimer = Math.max(0, p.delayTimer - dt);
          if (p.delayTimer === 0) {
            p.spring.set(p.pendingTarget);
          }
        }
        const openAmt = p.spring.step(dt);
        p.pivot.rotation.x = p.flatAngle + (p.restTilt - p.flatAngle) * openAmt;
      }

      this.renderer.render(this.scene, this.camera);
    };
    requestAnimationFrame(loop);
  }
}

// =========================================================================
// AUTO-MOUNT ON ANY PEPAGOLD STORY PAGE
// =========================================================================
function initPopUpBookReader() {
  const stageEl = document.getElementById("popup-book-canvas");
  const scenesWrap = document.getElementById("reader-scenes");
  if (!stageEl || !scenesWrap) return;

  try {
    const testCanvas = document.createElement("canvas");
    const gl = testCanvas.getContext("webgl2") || testCanvas.getContext("webgl");
    if (!gl) return;
  } catch (_) {
    return;
  }

  const sceneEls = Array.from(scenesWrap.querySelectorAll("article.scene-card[data-scene-index]"));
  if (!sceneEls.length) return;

  const scenesData = sceneEls.map((el, idx) => {
    const img = el.querySelector(".scene-art img");
    const prose = el.querySelector(".scene-prose");
    return {
      index: idx,
      image: img ? img.getAttribute("src") : "",
      alt: img ? img.getAttribute("alt") : "",
      text: prose ? prose.textContent.trim() : "",
      hasDropcap: prose ? prose.classList.contains("has-dropcap") : idx === 0,
    };
  });

  document.body.classList.add("has-popup-3d");

  const proseOut = document.getElementById("popup-scene-prose");
  const counterOut = document.getElementById("popup-page-counter");
  const prevBtn = document.getElementById("popup-prev-page");
  const nextBtn = document.getElementById("popup-next-page");
  const prevSideBtn = document.getElementById("popup-side-prev");
  const nextSideBtn = document.getElementById("popup-side-next");
  const pills = Array.from(document.querySelectorAll("[data-scene-link]"));
  const guideEl = document.getElementById("family-guide");
  const isEn = document.body.getAttribute("data-lang") === "en";

  function syncTextAndControls(idx) {
    const s = scenesData[idx];
    if (proseOut && s) {
      proseOut.classList.add("is-swapping");
      setTimeout(() => {
        proseOut.textContent = s.text;
        proseOut.classList.toggle("has-dropcap", s.hasDropcap);
        proseOut.classList.remove("is-swapping");
      }, 120);
    }
    if (counterOut) {
      counterOut.textContent = isEn
        ? `Page ${idx + 1} of ${scenesData.length}`
        : `Hoja ${idx + 1} de ${scenesData.length}`;
    }
    if (prevBtn) prevBtn.disabled = idx === 0;
    if (prevSideBtn) prevSideBtn.disabled = idx === 0;

    if (nextBtn) {
      const isLast = idx === scenesData.length - 1;
      nextBtn.textContent = isLast
        ? (isEn ? "Family guide ✦" : "Guía en familia ✦")
        : (isEn ? "Next page →" : "Siguiente hoja →");
    }

    pills.forEach((pill) => {
      pill.classList.toggle("is-active", pill.getAttribute("data-scene-link") === String(idx + 1));
    });
  }

  const book = new PopUpBookEngine(stageEl, scenesData, {
    onPageChange: syncTextAndControls,
    onReachEnd: () => {
      if (guideEl) {
        guideEl.scrollIntoView({ behavior: "smooth", block: "start" });
        pills.forEach((pill) => {
          pill.classList.toggle("is-active", pill.getAttribute("data-scene-link") === "guide");
        });
      }
    },
  });

  window.PepaGoldPopUpBook = book;

  if (prevBtn) prevBtn.addEventListener("click", () => book.prev());
  if (nextBtn) nextBtn.addEventListener("click", () => book.next());
  if (prevSideBtn) prevSideBtn.addEventListener("click", () => book.prev());
  if (nextSideBtn) nextSideBtn.addEventListener("click", () => book.next());

  pills.forEach((pill) => {
    pill.addEventListener("click", (e) => {
      const target = pill.getAttribute("data-scene-link");
      if (target && target !== "guide") {
        e.preventDefault();
        const num = parseInt(target, 10);
        if (!Number.isNaN(num)) {
          const wrap = document.getElementById("popup-book-stage");
          if (wrap) wrap.scrollIntoView({ behavior: "smooth", block: "center" });
          book.goTo(num - 1);
        }
      }
    });
  });

  document.addEventListener("keydown", (e) => {
    const tag = e.target && e.target.tagName ? e.target.tagName.toLowerCase() : "";
    if (tag === "input" || tag === "textarea" || tag === "select") return;
    const drawer = document.getElementById("library-drawer");
    if (drawer && drawer.classList.contains("is-open")) return;
    if (e.key === "ArrowRight") {
      e.preventDefault();
      book.next();
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      book.prev();
    }
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initPopUpBookReader);
} else {
  initPopUpBookReader();
}
