<script setup>
import { computed, onMounted, ref } from "vue";
import { QrCode, Download, X, Printer } from "lucide-vue-next";
import StatusBadge from "../components/StatusBadge.vue";
import StatGrid from "../components/StatGrid.vue";
import { parkingApi } from "../api/parking";

const spaces = ref([]);
const stats = ref({});
const loading = ref(false);
const error = ref("");
const qrModalSpace = ref(null);
const qrLoading = ref(false);
const qrImage = ref("");
const qrScanUrl = ref("");
const batchQrVisible = ref(false);
const batchQrLoading = ref(false);
const batchQrItems = ref([]);

const statItems = computed(() => [
  { label: "总车位", value: spaces.value.length },
  { label: "空闲", value: stats.value.free || 0 },
  { label: "占用", value: stats.value.occupied || 0 },
  { label: "预约", value: stats.value.reserved || 0 },
  { label: "维护", value: stats.value.maintenance || 0 },
]);

async function loadSpaces() {
  loading.value = true;
  error.value = "";
  try {
    const data = await parkingApi.getSpaces();
    spaces.value = data.items;
    stats.value = data.stats;
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}

async function updateStatus(space, status) {
  const plate = status === "occupied" ? space.plate_number || "临A00001" : null;
  await parkingApi.updateSpace(space.id, { status, plate_number: plate });
  await loadSpaces();
}

async function showQrcode(space) {
  qrModalSpace.value = space;
  qrLoading.value = true;
  qrImage.value = "";
  qrScanUrl.value = "";
  try {
    const data = await parkingApi.getSpaceQrcode(space.id);
    qrImage.value = data.image_base64;
    qrScanUrl.value = data.scan_url;
  } catch (err) {
    error.value = err.message;
  } finally {
    qrLoading.value = false;
  }
}

function closeQrcode() {
  qrModalSpace.value = null;
  qrImage.value = "";
  qrScanUrl.value = "";
}

function downloadQrImage() {
  if (!qrImage.value || !qrModalSpace.value) return;
  const a = document.createElement("a");
  a.href = qrImage.value;
  a.download = `qr_${qrModalSpace.value.code}.png`;
  a.click();
}

async function showBatchQrcodes() {
  batchQrVisible.value = true;
  batchQrLoading.value = true;
  batchQrItems.value = [];
  try {
    const data = await parkingApi.getQrcodesBatch();
    batchQrItems.value = data.items;
  } catch (err) {
    error.value = err.message;
  } finally {
    batchQrLoading.value = false;
  }
}

function closeBatchQrcodes() {
  batchQrVisible.value = false;
  batchQrItems.value = [];
}

function printQrcodes() {
  window.print();
}

onMounted(loadSpaces);
</script>

<template>
  <div class="page-stack">
    <header class="page-header">
      <div>
        <h2>车位状态监控</h2>
        <p>实时查看车位占用、预约和维护状态，扫描二维码可进行入场登记。</p>
      </div>
      <div class="header-actions">
        <button class="secondary-button" type="button" @click="showBatchQrcodes">
          <Printer :size="16" />
          <span>批量二维码</span>
        </button>
        <button class="primary-button" type="button" @click="loadSpaces">刷新</button>
      </div>
    </header>

    <StatGrid :stats="statItems" />
    <p v-if="error" class="error-text">{{ error }}</p>

    <div class="space-grid" :class="{ muted: loading }">
      <article v-for="space in spaces" :key="space.id" class="space-card">
        <div>
          <strong>{{ space.code }}</strong>
          <span>{{ space.area }}</span>
        </div>
        <StatusBadge :status="space.status" />
        <p>{{ space.plate_number || "无绑定车辆" }}</p>
        <div class="space-actions">
          <select :value="space.status" @change="updateStatus(space, $event.target.value)">
            <option value="free">空闲</option>
            <option value="occupied">占用</option>
            <option value="reserved">预约</option>
            <option value="maintenance">维护</option>
          </select>
          <button class="small-button qr-button" type="button" @click="showQrcode(space)" title="查看二维码">
            <QrCode :size="16" />
          </button>
        </div>
      </article>
    </div>

    <div v-if="qrModalSpace" class="modal-overlay" @click.self="closeQrcode">
      <div class="modal-panel">
        <div class="modal-header">
          <h3>车位二维码 - {{ qrModalSpace.code }}</h3>
          <button class="icon-button" type="button" @click="closeQrcode" title="关闭">
            <X :size="18" />
          </button>
        </div>
        <div class="qr-content">
          <div v-if="qrLoading" class="qr-loading">生成中...</div>
          <div v-else class="qr-image-wrapper">
            <img :src="qrImage" :alt="`车位 ${qrModalSpace.code} 二维码`" />
            <p class="hint-text">扫码后查看车位状态并发起入场登记</p>
          </div>
        </div>
        <div class="modal-footer">
          <button class="secondary-button" type="button" @click="closeQrcode">关闭</button>
          <button class="primary-button" type="button" @click="downloadQrImage">
            <Download :size="16" />
            <span>下载二维码</span>
          </button>
        </div>
      </div>
    </div>

    <div v-if="batchQrVisible" class="modal-overlay batch-overlay" @click.self="closeBatchQrcodes">
      <div class="modal-panel batch-panel">
        <div class="modal-header">
          <h3>全部车位二维码</h3>
          <div class="header-actions">
            <button class="secondary-button" type="button" @click="printQrcodes">
              <Printer :size="16" />
              <span>打印</span>
            </button>
            <button class="icon-button" type="button" @click="closeBatchQrcodes" title="关闭">
              <X :size="18" />
            </button>
          </div>
        </div>
        <div v-if="batchQrLoading" class="qr-loading">批量生成中...</div>
        <div v-else class="batch-qr-grid no-print-break">
          <div v-for="item in batchQrItems" :key="item.id" class="batch-qr-card">
            <div class="batch-qr-title">{{ item.code }} · {{ item.area }}</div>
            <img :src="item.image_base64" :alt="`车位 ${item.code} 二维码`" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.header-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.header-actions button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.space-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.qr-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  min-height: 40px;
  padding: 0;
  flex-shrink: 0;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(20, 35, 30, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  padding: 20px;
}

.batch-overlay {
  align-items: flex-start;
  overflow-y: auto;
  padding: 40px 20px;
}

.modal-panel {
  background: #ffffff;
  border-radius: 12px;
  width: 100%;
  max-width: 420px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
  overflow: hidden;
}

.batch-panel {
  max-width: 1000px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 22px;
  border-bottom: 1px solid #e5ece8;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
}

.icon-button {
  background: transparent;
  border: 0;
  cursor: pointer;
  color: #607169;
  padding: 4px;
  border-radius: 6px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.icon-button:hover {
  background: #eef2ef;
  color: #16211d;
}

.qr-content {
  padding: 28px;
  display: flex;
  justify-content: center;
}

.qr-loading {
  padding: 40px;
  color: #65746e;
  text-align: center;
}

.qr-image-wrapper {
  text-align: center;
}

.qr-image-wrapper img {
  width: 240px;
  height: 240px;
  display: block;
  margin: 0 auto 12px;
}

.modal-footer {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  padding: 16px 22px;
  border-top: 1px solid #e5ece8;
  background: #fafcfb;
}

.modal-footer button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.batch-qr-grid {
  padding: 22px;
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
}

.batch-qr-card {
  background: #ffffff;
  border: 1px solid #dde6e1;
  border-radius: 8px;
  padding: 14px;
  text-align: center;
  page-break-inside: avoid;
}

.batch-qr-title {
  font-weight: 700;
  font-size: 15px;
  margin-bottom: 10px;
  color: #16211d;
}

.batch-qr-card img {
  width: 140px;
  height: 140px;
}

@media print {
  .batch-overlay {
    position: static;
    background: transparent;
    padding: 0;
    overflow: visible;
  }
  .modal-panel {
    box-shadow: none;
    max-width: 100%;
    border-radius: 0;
  }
  .modal-header,
  .modal-footer {
    display: none;
  }
  .no-print-break {
    padding: 0;
  }
}
</style>
