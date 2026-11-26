<script setup>
import { onMounted, reactive, ref, watch } from "vue";
import {
  checkHealth,
  downloadPointsCsv,
  generatePoints,
} from "./services/api";

const params = reactive({
  iterations: 20,
  imageWidth: 4928,
  imageHeight: 3264,
  margin: 0,
  seed: "",
});

const distancesFile = ref(null);
const showTriangles = ref(true);
const loading = ref(false);
const downloading = ref(false);
const serverStatus = ref("checking");
const errorMessage = ref("");
const result = ref(null);
const canvasRef = ref(null);

function handleFileChange(event) {
  const file = event.target.files?.[0] || null;
  distancesFile.value = file;
}

function drawPreview() {
  const canvas = canvasRef.value;
  if (!canvas || !result.value) return;

  const ctx = canvas.getContext("2d");
  const { image_width: imgW, image_height: imgH, points } = result.value;

  const displayW = canvas.width;
  const displayH = Math.round((imgH / imgW) * displayW);
  canvas.height = displayH;

  const scaleX = displayW / imgW;
  const scaleY = displayH / imgH;

  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, displayW, displayH);

  ctx.strokeStyle = "#e2e8f0";
  ctx.lineWidth = 1;
  ctx.strokeRect(0, 0, displayW, displayH);

  const radius = Math.max(2.5, Math.min(5, 180 / Math.sqrt(points.length + 1)));

  for (const p of points) {
    const ax = p.xa * scaleX;
    const ay = p.ya * scaleY;
    const bx = p.xb * scaleX;
    const by = p.yb * scaleY;
    const cx = p.xc * scaleX;
    const cy = p.yc * scaleY;

    if (showTriangles.value) {
      ctx.strokeStyle = "rgba(100, 116, 139, 0.55)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(bx, by);
      ctx.lineTo(cx, cy);
      ctx.closePath();
      ctx.stroke();
    }

    // Left eye (blue)
    ctx.fillStyle = "#2563eb";
    ctx.beginPath();
    ctx.arc(ax, ay, radius, 0, Math.PI * 2);
    ctx.fill();

    // Right eye (teal)
    ctx.fillStyle = "#0d9488";
    ctx.beginPath();
    ctx.arc(bx, by, radius, 0, Math.PI * 2);
    ctx.fill();

    // Digestive tract (dark slate)
    ctx.fillStyle = "#0f172a";
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.fill();
  }
}

async function handleGenerate() {
  errorMessage.value = "";
  loading.value = true;
  try {
    result.value = await generatePoints(params, distancesFile.value);
    serverStatus.value = "online";
    drawPreview();
  } catch (err) {
    errorMessage.value = err.message || "Failed to generate points.";
  } finally {
    loading.value = false;
  }
}

async function handleDownloadCsv() {
  errorMessage.value = "";
  downloading.value = true;
  try {
    await downloadPointsCsv(params, distancesFile.value);
  } catch (err) {
    errorMessage.value = err.message || "Failed to download CSV.";
  } finally {
    downloading.value = false;
  }
}

watch(showTriangles, () => {
  drawPreview();
});

onMounted(async () => {
  try {
    await checkHealth();
    serverStatus.value = "online";
  } catch {
    serverStatus.value = "offline";
  }
});
</script>

<template>
  <main class="container">
    <header class="header">
      <div>
        <h1>Synthetic Triangular Pattern Generator</h1>
        <p class="subtitle">For larvae experimentation</p>
        <p class="subtitle">
          Generate 2D landmark coordinates (left eye, right eye, digestive tract)
          and export as CSV.
        </p>
      </div>
      <span :class="['badge', serverStatus]">
        <template v-if="serverStatus === 'checking'">Waking API...</template>
        <template v-else-if="serverStatus === 'online'">API Online</template>
        <template v-else>API Offline</template>
      </span>
    </header>

    <div class="layout">
      <section class="panel">
        <form @submit.prevent="handleGenerate" class="form">
          <label>
            Iterations (1–10,000)
            <input
              v-model.number="params.iterations"
              type="number"
              min="1"
              max="10000"
              required
            />
          </label>

          <div class="row">
            <label>
              Image Width (px)
              <input
                v-model.number="params.imageWidth"
                type="number"
                min="100"
                max="20000"
                required
              />
            </label>
            <label>
              Image Height (px)
              <input
                v-model.number="params.imageHeight"
                type="number"
                min="100"
                max="20000"
                required
              />
            </label>
          </div>

          <div class="row">
            <label>
              Border Margin (px)
              <input
                v-model.number="params.margin"
                type="number"
                min="0"
                step="1"
              />
            </label>
            <label>
              Random Seed (optional)
              <input
                v-model="params.seed"
                type="number"
                placeholder="e.g. 42"
              />
            </label>
          </div>

          <label>
            Custom distancias.csv (optional)
            <input type="file" accept=".csv,text/csv" @change="handleFileChange" />
          </label>

          <label class="checkbox">
            <input v-model="showTriangles" type="checkbox" />
            Show connecting triangles (optional)
          </label>

          <div class="actions">
            <button type="submit" class="btn primary" :disabled="loading">
              {{ loading ? "Generating..." : "Generate Preview" }}
            </button>
            <button
              type="button"
              class="btn secondary"
              :disabled="downloading"
              @click="handleDownloadCsv"
            >
              {{ downloading ? "Exporting..." : "Download CSV" }}
            </button>
          </div>

          <p v-if="errorMessage" class="error">{{ errorMessage }}</p>
        </form>

        <div class="legend">
          <span><i class="dot left"></i> Left eye (xa, ya)</span>
          <span><i class="dot right"></i> Right eye (xb, yb)</span>
          <span><i class="dot belly"></i> Digestive tract (xc, yc)</span>
        </div>
      </section>

      <section class="panel preview-panel">
        <div class="preview-header">
          <h2>Canvas Preview</h2>
          <span v-if="result" class="meta">
            {{ result.count }} larvae · {{ result.image_width }}×{{
              result.image_height
            }}
          </span>
        </div>

        <canvas
          v-show="result"
          ref="canvasRef"
          width="900"
          height="596"
          class="canvas"
        ></canvas>

        <div v-if="!result" class="empty-state">
          Click <strong>Generate Preview</strong> to render synthetic landmarks.
        </div>
      </section>
    </div>
  </main>
</template>