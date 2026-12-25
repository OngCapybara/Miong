import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { VRMAnimationLoaderPlugin, createVRMAnimationClip } from '@pixiv/three-vrm-animation';

const statusEl = document.getElementById('status');
const animTest = document.getElementById('animTest');
const VRMA_LIST = [
  'Dance1', 'Dance2', 'Dance3', 'Dance4', 'Dance5',
  'FullBody', 'Greeting', 'KneeBob', 'Peace', 'Pose',
  'ShakeOut', 'Shoot', 'Spin', 'Squat', 'Thinking', 'Wave', 'Jump'
];
VRMA_LIST.forEach(n => {
  const opt = document.createElement('option');
  opt.value = n;
  opt.textContent = n + '.vrma';
  animTest.appendChild(opt);
});
animTest.onchange = () => { if (animTest.value) mainkanAnimasi(animTest.value, 6.0); };

const btnTalk = document.getElementById('btnTalk');
const btnCamTalk = document.getElementById('btnCamTalk');
const btnLook = document.getElementById('btnLook');

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(28, window.innerWidth / window.innerHeight, 0.1, 20);
camera.position.set(0, 0.95, 2.85);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(window.devicePixelRatio);
document.body.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0.90, 0);
controls.update();

const dirLight = new THREE.DirectionalLight(0xffffff, 2.2);
dirLight.position.set(1, 2, 2);
scene.add(dirLight);
scene.add(new THREE.AmbientLight(0xffffff, 1.1));

let currentVrm = null, mixer = null;
let idleAction = null, currentAction = null, actionTimer = 0;
let targetMouth = 0, smoothMouth = 0, activeClipName = 'StandingIdle';
let ws = null, isRecording = false, useCamOnStop = false;
const clipCache = {};

// PENTING: Pisahkan loader VRM dan loader VRMA agar plugin tidak bentrok!
const vrmLoader = new GLTFLoader();
vrmLoader.register((parser) => new VRMLoaderPlugin(parser));

const vrmaLoader = new GLTFLoader();
vrmaLoader.register((parser) => new VRMAnimationLoaderPlugin(parser));

function kirimRigInfo() {
  if (!currentVrm || !ws || ws.readyState !== WebSocket.OPEN) return;
  const bones = Object.keys(currentVrm.humanoid?.humanBones || {});
  const expressions = currentVrm.expressionManager
    ? Object.keys(currentVrm.expressionManager.expressionMap || {})
    : [];
  ws.send(JSON.stringify({ type: 'rig_info', bones, expressions }));
}

async function muatVrma(namaFile) {
  if (!currentVrm || !mixer) return null;
  if (clipCache[namaFile]) return clipCache[namaFile];
  try {
    const gltf = await vrmaLoader.loadAsync(`./animations/${namaFile}.vrma`);
    const vrmAnim = gltf.userData.vrmAnimations?.[0];
    if (!vrmAnim) {
      console.warn(`File ${namaFile}.vrma tidak valid VRMA`);
      return null;
    }
    const clip = createVRMAnimationClip(vrmAnim, currentVrm);
    const action = mixer.clipAction(clip);
    action.setLoop(THREE.LoopRepeat);
    clipCache[namaFile] = action;
    return action;
  } catch (e) {
    console.warn(`Gagal memuat ${namaFile}.vrma:`, e);
    return null;
  }
}

async function mainkanAnimasi(nama, durasi = 4.5) {
  let nextAction = await muatVrma(nama);
  // Jika file yg dipilih rusak/gagal, fallback ke Greeting atau Wave agar tidak pernah T-pose!
  if (!nextAction) nextAction = await muatVrma('Greeting') || idleAction;
  if (!nextAction) return;

  activeClipName = nama;
  actionTimer = durasi;

  if (currentAction && currentAction !== nextAction) {
    nextAction.reset().setEffectiveTimeScale(1.0).setEffectiveWeight(1.0).fadeIn(0.35).play();
    currentAction.fadeOut(0.35);
  } else {
    nextAction.reset().play();
  }
  currentAction = nextAction;
  statusEl.textContent = `✨ Miong memutar: [${nama}.vrma] (${durasi}s)`;
}

function kembaliKeIdle() {
  if (!idleAction || currentAction === idleAction) return;
  activeClipName = 'StandingIdle';
  idleAction.reset().setEffectiveTimeScale(1.0).setEffectiveWeight(1.0).fadeIn(0.45).play();
  if (currentAction) currentAction.fadeOut(0.45);
  currentAction = idleAction;
  statusEl.textContent = '🟢 Miong Siap! (VRMA Motion + Vision + Suara Lokal)';
}

vrmLoader.load('./miong.vrm', async (gltf) => {
  const vrm = gltf.userData.vrm;
  VRMUtils.removeUnnecessaryVertices(gltf.scene);
  VRMUtils.removeUnnecessaryJoints(gltf.scene);
  vrm.scene.rotation.y = Math.PI;
  scene.add(vrm.scene);
  currentVrm = vrm;
  mixer = new THREE.AnimationMixer(vrm.scene);

  kirimRigInfo();

  idleAction = await muatVrma('StandingIdle');
  if (idleAction) {
    idleAction.play();
    currentAction = idleAction;
  }
  statusEl.textContent = '🟢 Miong Siap! (VRMA Motion + Vision + Suara Lokal)';
});

function connectWS() {
  ws = new WebSocket('ws://127.0.0.1:8766');
  ws.onopen = () => {
    kirimRigInfo();
  };
  ws.onmessage = (e) => {
    const data = JSON.parse(e.data);
    if (data.type === 'action') {
      mainkanAnimasi(data.action, data.duration || 4.5);
    } else if (data.type === 'status' && actionTimer <= 0) {
      statusEl.textContent = data.text;
    } else if (data.type === 'mouth') {
      targetMouth = data.mouth || 0;
    }
  };
  ws.onclose = () => setTimeout(connectWS, 1000);
}
connectWS();

function toggleRecord(withCam) {
  if (!ws || ws.readyState !== WebSocket.OPEN) return;
  if (!isRecording) {
    isRecording = true;
    useCamOnStop = withCam;
    ws.send(JSON.stringify({ cmd: 'start_rec' }));
    statusEl.textContent = withCam
      ? '📸🎙️ Miong mendengarkan (dengan kamera)... Klik lagi untuk kirim!'
      : '🎙️ Miong mendengarkan... Klik lagi untuk kirim!';
    (withCam ? btnCamTalk : btnTalk).classList.add('recording');
    (withCam ? btnCamTalk : btnTalk).textContent = '⏹️ Selesai Bicara';
  } else {
    isRecording = false;
    ws.send(JSON.stringify({ cmd: 'stop_rec', cam: useCamOnStop }));
    btnTalk.classList.remove('recording');
    btnCamTalk.classList.remove('recording');
    btnTalk.textContent = '🎙️ Bicara';
    btnCamTalk.textContent = '📸 Tanya + Kamera';
  }
}

btnTalk.onclick = () => toggleRecord(false);
btnCamTalk.onclick = () => toggleRecord(true);
btnLook.onclick = () => {
  if (ws && ws.readyState === WebSocket.OPEN && !isRecording) {
    ws.send(JSON.stringify({ cmd: 'quick_look' }));
  }
};

const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const delta = clock.getDelta();
  const t = clock.elapsedTime;

  if (actionTimer > 0) {
    actionTimer -= delta;
    if (actionTimer <= 0) kembaliKeIdle();
  }

  if (mixer) mixer.update(delta);

  if (currentVrm) {
    smoothMouth += (targetMouth - smoothMouth) * 0.45;
    const blinkCycle = t % 3.5;
    const blinkVal = (blinkCycle > 3.35) ? Math.sin(((blinkCycle - 3.35) / 0.15) * Math.PI) : 0;
    const expr = currentVrm.expressionManager;

    if (expr) {
      const name = activeClipName.toLowerCase();
      expr.setValue('blink', blinkVal);
      expr.setValue('aa', smoothMouth);
      expr.setValue('happy', (name.includes('greeting') || name.includes('clapping') || name.includes('peace') || name.includes('blush') || name.includes('wave') || name.includes('dance') || name.includes('jump')) ? 0.85 : 0.15);
      expr.setValue('angry', name.includes('angry') ? 0.9 : 0);
      expr.setValue('sad', (name.includes('sleepy') || name.includes('sad')) ? 0.8 : 0);
      expr.setValue('surprised', (name.includes('shoot') || name.includes('lookaround') || name.includes('surprised')) ? 0.7 : 0);
    }
    currentVrm.update(delta);
  }
  renderer.render(scene, camera);
}
animate();

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});