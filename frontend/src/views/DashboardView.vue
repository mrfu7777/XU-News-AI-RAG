<template>
  <el-container class="dashboard-container">
    <el-aside width="200px" class="aside">
      <div class="logo">Xu AI News</div>
      <el-menu default-active="1" class="el-menu-vertical" @select="handleSelect">
        <el-menu-item index="1">
          <el-icon><Document /></el-icon>
          <span>News Management</span>
        </el-menu-item>
        <el-menu-item index="2">
          <el-icon><PieChart /></el-icon>
          <span>Statistics</span>
        </el-menu-item>
        <el-menu-item index="3">
          <el-icon><ChatLineRound /></el-icon>
          <span>AI Chat</span>
        </el-menu-item>
      </el-menu>
      <div class="logout-container">
        <el-button type="danger" plain @click="logout" size="small">Logout</el-button>
      </div>
    </el-aside>

    <el-container>
      <el-header class="header">
        <h2>{{ currentTitle }}</h2>
      </el-header>
      <el-main>

        <!-- Tab 1: News Management -->
        <div v-if="activeTab === '1'">
          <el-table :data="newsList" stripe style="width: 100%" v-loading="loadingNews">
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="title" label="Title" />
            <el-table-column prop="source" label="Source" width="120" />
            <el-table-column prop="created_at" label="Date" width="180">
              <template #default="scope">
                {{ formatDate(scope.row.created_at) }}
              </template>
            </el-table-column>
            <el-table-column fixed="right" label="Operations" width="120">
              <template #default="scope">
                <el-popconfirm title="Are you sure to delete this?" @confirm="deleteNews(scope.row.id)">
                  <template #reference>
                    <el-button link type="danger" size="small">Delete</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- Tab 2: Statistics -->
        <div v-if="activeTab === '2'">
          <el-row :gutter="20">
            <el-col :span="12" v-for="item in stats" :key="item.keyword">
              <div class="stat-item">
                <span>{{ item.keyword }}</span>
                <el-progress :percentage="Math.min(item.count, 100)" :format="() => item.count" />
              </div>
            </el-col>
          </el-row>
        </div>

        <!-- Tab 3: AI Chat -->
        <div v-if="activeTab === '3'" class="chat-container">
          <div class="chat-messages" ref="chatBoxRef">
            <div v-for="(msg, index) in chatMessages" :key="index" :class="['message', msg.role === 'user' ? 'user-msg' : 'ai-msg']">
              <div class="message-content" v-if="msg.role === 'user'">
                {{ msg.content }}
              </div>
              <div class="message-content" v-else v-html="renderMarkdown(msg.content)"></div>
            </div>
          </div>
          <div class="chat-input">
            <el-input
              v-model="chatInput"
              placeholder="Ask a question..."
              @keyup.enter="sendMessage"
              :disabled="chatLoading"
            >
              <template #append>
                <el-button :loading="chatLoading" @click="sendMessage">Send</el-button>
              </template>
            </el-input>
            <div class="settings-link">
              <el-button link type="info" size="small" @click="showSettings = true">Settings</el-button>
            </div>
          </div>
        </div>

      </el-main>
    </el-container>

    <!-- Settings Modal -->
    <el-dialog v-model="showSettings" title="Settings" width="30%">
      <el-form label-position="top">
        <el-form-item label="N8N Webhook URL">
          <el-input v-model="n8nWebhookUrl" placeholder="http://n8n-instance:5678/webhook/..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="showSettings = false">Cancel</el-button>
          <el-button type="primary" @click="saveSettings">Save</el-button>
        </span>
      </template>
    </el-dialog>

  </el-container>
</template>

<script setup>
import { ref, onMounted, computed, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { Document, PieChart, ChatLineRound } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import api from '../api'
import axios from 'axios'
import { marked } from 'marked'

const router = useRouter()
const activeTab = ref('1')
const newsList = ref([])
const loadingNews = ref(false)
const stats = ref([])
const chatInput = ref('')
const chatMessages = ref([
  { role: 'ai', content: 'Hello! Ask me anything about the collected news.' }
])
const chatLoading = ref(false)
const chatBoxRef = ref(null)
const showSettings = ref(false)
const n8nWebhookUrl = ref(localStorage.getItem('N8N_WEBHOOK_URL') || 'https://n8n.myaigc.top/webhook/chat')

const currentTitle = computed(() => {
  switch(activeTab.value) {
    case '1': return 'News Management'
    case '2': return 'Keyword Statistics'
    case '3': return 'AI Assistant'
    default: return 'Dashboard'
  }
})

const handleSelect = (index) => {
  activeTab.value = index
  if (index === '1') fetchNews()
  if (index === '2') fetchStats()
}

const renderMarkdown = (text) => {
  return marked(text || '')
}

const formatDate = (isoString) => {
  if (!isoString) return ''
  return new Date(isoString).toLocaleString()
}

const fetchNews = async () => {
  loadingNews.value = true
  try {
    const response = await api.get('/news/list')
    newsList.value = response.data
  } catch (error) {
    const message = error?.response?.data?.error || error?.message || 'Failed to fetch news'
    ElMessage.error(message)
  } finally {
    loadingNews.value = false
  }
}

const deleteNews = async (id) => {
  try {
    await api.post('/news/delete', { id })
    ElMessage.success('Deleted successfully')
    fetchNews()
  } catch (error) {
    const message = error?.response?.data?.error || error?.message || 'Delete failed'
    ElMessage.error(message)
  }
}

const fetchStats = async () => {
  try {
    const response = await api.get('/stats')
    stats.value = response.data
  } catch (error) {
    const message = error?.response?.data?.error || error?.message || 'Failed to fetch stats'
    ElMessage.error(message)
  }
}

const sendMessage = async () => {
  const text = chatInput.value.trim()
  if (!text) return

  chatMessages.value.push({ role: 'user', content: text })
  chatInput.value = ''
  chatLoading.value = true
  scrollToBottom()

  try {
    // Call our Backend Proxy
    // We send the n8n URL to the backend so it knows where to proxy
    // If n8nWebhookUrl is empty, backend will just use local search
    const response = await api.post('/chat', {
        question: text,
        n8n_url: n8nWebhookUrl.value
    })

    const answer = response.data.answer
    chatMessages.value.push({ role: 'ai', content: answer })
  } catch (error) {
    const message = error?.response?.data?.error || error?.message || 'Unknown error'
    chatMessages.value.push({ role: 'ai', content: `Error: ${message}` })
  } finally {
    chatLoading.value = false
    scrollToBottom()
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (chatBoxRef.value) {
      chatBoxRef.value.scrollTop = chatBoxRef.value.scrollHeight
    }
  })
}

const saveSettings = () => {
  localStorage.setItem('N8N_WEBHOOK_URL', n8nWebhookUrl.value)
  showSettings.value = false
  ElMessage.success('Settings saved')
}

const logout = () => {
  localStorage.removeItem('token')
  router.push('/login')
}

onMounted(() => {
  fetchNews()
})
</script>

<style scoped>
.dashboard-container {
  height: 100vh;
}
.aside {
  background-color: #fff;
  border-right: 1px solid #e6e6e6;
  display: flex;
  flex-direction: column;
}
.logo {
  height: 60px;
  line-height: 60px;
  text-align: center;
  font-size: 20px;
  font-weight: bold;
  background-color: #545c64;
  color: #fff;
}
.el-menu-vertical {
  border-right: none;
  flex: 1;
}
.header {
  background-color: #fff;
  border-bottom: 1px solid #e6e6e6;
  display: flex;
  align-items: center;
  padding: 0 20px;
}
.stat-item {
  background: #fff;
  padding: 20px;
  margin-bottom: 20px;
  border-radius: 4px;
}
.chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 120px);
}
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #f9f9f9;
  border-radius: 4px;
  margin-bottom: 20px;
}
.message {
  margin-bottom: 15px;
  display: flex;
}
.user-msg {
  justify-content: flex-end;
}
.ai-msg {
  justify-content: flex-start;
}
.message-content {
  max-width: 70%;
  padding: 10px 15px;
  border-radius: 8px;
  word-break: break-word;
  white-space: pre-wrap;
}
.user-msg .message-content {
  background-color: #409EFF;
  color: white;
}
.ai-msg .message-content {
  background-color: #fff;
  border: 1px solid #dcdfe6;
}
.ai-msg .message-content :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 10px 0;
}
.ai-msg .message-content :deep(th),
.ai-msg .message-content :deep(td) {
  border: 1px solid #ddd;
  padding: 8px;
}
.ai-msg .message-content :deep(th) {
  background-color: #f2f2f2;
  text-align: left;
}
.logout-container {
  padding: 20px;
  text-align: center;
  border-top: 1px solid #e6e6e6;
}
.settings-link {
  margin-top: 5px;
  text-align: right;
}
</style>
