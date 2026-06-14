<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { Car, CheckCircle2, AlertCircle, ArrowLeft, MapPin, Clock, RefreshCw } from "lucide-vue-next";
import StatusBadge from "../components/StatusBadge.vue";
import { parkingApi } from "../api/parking";

const props = defineProps({
  spaceCode: {
    type: String,
    default: "",
  },
  onBack: {
    type: Function,
    default: null,
  },
});

const space = ref(null);
const loading = ref(false);
const error = ref("");
const submitting = ref(false);
const entrySuccess = ref(false);
const successOrder = ref(null);

const entryForm = reactive({
  plate_number: "",
});

const canEntry = computed(() => {
  return space.value && ["free", "reserved"].includes(space.value.status);
});

async function loadSpace() {
  if (!props.spaceCode) {
    error.value = "车位编码缺失";
    return;
  }
  loading.value = true;
  error.value = "";
  entrySuccess.value = false;
  successOrder.value = null;
  try {
    const data = await parkingApi.getSpaceByCode(props.spaceCode);
    space.value = data;
  } catch (err) {
    error.value = err.message;
    space.value = null;
  } finally {
    loading.value = false;
  }
}

async function submitEntry() {
  if (!canEntry.value || !entryForm.plate_number.trim()) return;
  submitting.value = true;
  error.value = "";
  try {
    const result = await parkingApi.entry({
      plate_number: entryForm.plate_number.trim().toUpperCase(),
      space_code: props.spaceCode,
    });
    entrySuccess.value = true;
    successOrder.value = result;
    await loadSpace();
  } catch (err) {
    error.value = err.message;
  } finally {
    submitting.value = false;
  }
}

function resetEntry() {
  entryForm.plate_number = "";
  entrySuccess.value = false;
  successOrder.value = null;
}

watch(
  () => props.spaceCode,
  () => {
    loadSpace();
  }
);

onMounted(loadSpace);
</script>

<template>
  <div class="scan-page">
    <div class="scan-header">
      <button v-if="onBack" class="back-button" type="button" @click="onBack">
        <ArrowLeft :size="20" />
      </button>
      <div class="scan-title">
        <Car :size="22" />
        <h1>车位扫码登记</h1>
      </div>
    </div>

    <div v-if="loading" class="scan-loading">
      <RefreshCw :size="28" class="spin" />
      <p>加载车位信息中...</p>
    </div>

    <div v-else-if="error && !space" class="scan-error">
      <AlertCircle :size="36" />
      <h2>加载失败</h2>
      <p>{{ error }}</p>
      <button class="primary-button" type="button" @click="loadSpace">重新加载</button>
    </div>

    <div v-else-if="space" class="scan-content">
      <div class="space-info-card">
        <div class="space-info-header">
          <div>
            <h2>{{ space.code }}</h2>
            <div class="space-area">
              <MapPin :size="14" />
              <span>{{ space.area }}</span>
            </div>
          </div>
          <StatusBadge :status="space.status" />
        </div>
        <div v-if="space.plate_number" class="space-plate">
          <Car :size="16" />
          <span>当前车辆：{{ space.plate_number }}</span>
        </div>
        <div class="space-updated">
          <Clock :size="14" />
          <span>最后更新：{{ space.updated_at }}</span>
        </div>
      </div>

      <div v-if="entrySuccess && successOrder" class="success-card">
        <CheckCircle2 :size="40" />
        <h3>入场登记成功</h3>
        <div class="success-info">
          <p><strong>订单编号：</strong>#{{ successOrder.id }}</p>
          <p><strong>车牌号码：</strong>{{ successOrder.plate_number }}</p>
          <p><strong>车位编号：</strong>{{ successOrder.space_code }}</p>
          <p><strong>入场时间：</strong>{{ successOrder.entry_time }}</p>
        </div>
        <button class="secondary-button" type="button" @click="resetEntry">再次登记</button>
      </div>

      <div v-else-if="canEntry" class="entry-form-card">
        <h3>车辆入场登记</h3>
        <p class="hint-text">请输入车辆牌照号码进行入场登记</p>
        <form @submit.prevent="submitEntry">
          <label>
            车牌号码
            <input
              v-model="entryForm.plate_number"
              type="text"
              placeholder="例如：沪A12345"
              maxlength="10"
              required
              :disabled="submitting"
            />
          </label>
          <p v-if="error" class="error-text">{{ error }}</p>
          <button class="primary-button" type="submit" :disabled="submitting || !entryForm.plate_number.trim()">
            <span v-if="submitting">登记中...</span>
            <span v-else>确认入场</span>
          </button>
        </form>
      </div>

      <div v-else class="notice-card">
        <AlertCircle :size="32" />
        <h3>车位暂不可入场</h3>
        <p v-if="space.status === 'occupied'">该车位已被占用，请选择其他车位。</p>
        <p v-else-if="space.status === 'maintenance'">该车位正在维护中，暂时无法使用。</p>
        <button class="secondary-button" type="button" @click="loadSpace">
          <RefreshCw :size="16" />
          <span>刷新状态</span>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.scan-page {
  min-height: 100vh;
  background: #eef2ef;
  padding-bottom: 40px;
}

.scan-header {
  background: linear-gradient(135deg, #12342c, #1f584c);
  color: white;
  padding: 24px 20px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.back-button {
  background: rgba(255, 255, 255, 0.12);
  border: 0;
  border-radius: 10px;
  color: white;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.back-button:hover {
  background: rgba(255, 255, 255, 0.2);
}

.scan-title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.scan-title h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
}

.scan-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;
  color: #65746e;
  gap: 12px;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.scan-loading p {
  margin: 0;
}

.scan-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 60px 24px;
  gap: 12px;
  color: #65746e;
}

.scan-error h2 {
  margin: 4px 0 0;
  color: #16211d;
  font-size: 20px;
}

.scan-error p {
  margin: 0;
  max-width: 320px;
}

.scan-error .primary-button {
  margin-top: 12px;
}

.scan-content {
  padding: 20px;
  display: grid;
  gap: 16px;
  max-width: 480px;
  margin: 0 auto;
}

.space-info-card,
.entry-form-card,
.success-card,
.notice-card {
  background: white;
  border-radius: 14px;
  padding: 22px;
  box-shadow: 0 10px 28px rgba(30, 50, 42, 0.08);
  display: grid;
  gap: 14px;
}

.space-info-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.space-info-header h2 {
  margin: 0;
  font-size: 28px;
  font-weight: 800;
  color: #16211d;
}

.space-area {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #65746e;
  font-size: 14px;
  margin-top: 4px;
}

.space-plate,
.space-updated {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: #52645d;
}

.space-plate {
  font-weight: 700;
  color: #157f63;
  background: #eef7f3;
  padding: 8px 12px;
  border-radius: 8px;
  width: fit-content;
}

.entry-form-card h3,
.success-card h3,
.notice-card h3 {
  margin: 0;
  font-size: 18px;
  color: #16211d;
}

.entry-form-card form {
  display: grid;
  gap: 14px;
}

.entry-form-card label {
  font-size: 14px;
}

.entry-form-card input {
  text-transform: uppercase;
  font-size: 16px;
  letter-spacing: 1px;
}

.entry-form-card button {
  width: 100%;
  min-height: 48px;
  font-size: 16px;
}

.entry-form-card button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.success-card {
  text-align: center;
  align-items: center;
  color: #157f63;
}

.success-card h3 {
  color: #157f63;
}

.success-info {
  background: #eef7f3;
  border-radius: 10px;
  padding: 14px 16px;
  text-align: left;
  display: grid;
  gap: 8px;
  width: 100%;
}

.success-info p {
  margin: 0;
  font-size: 14px;
  color: #365147;
}

.success-info strong {
  color: #16211d;
}

.success-card button {
  width: 100%;
}

.notice-card {
  text-align: center;
  align-items: center;
  color: #a13724;
}

.notice-card h3 {
  color: #a13724;
}

.notice-card p {
  margin: 0;
  color: #65746e;
}

.notice-card button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  justify-content: center;
}

.hint-text {
  color: #65746e;
  margin: 0;
  font-size: 14px;
}

.error-text {
  color: #a13724;
  margin: 0;
  font-size: 14px;
}
</style>
