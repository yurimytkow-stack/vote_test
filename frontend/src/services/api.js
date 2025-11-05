import axios from 'axios'
import CryptoJS from 'crypto-js'

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

export function generateDeviceFingerprint() {
  const userAgent = navigator.userAgent
  const screenResolution = `${window.screen.width}x${window.screen.height}`
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
  const language = navigator.language
  const platform = navigator.platform

  const fingerprintString = `${userAgent}|${screenResolution}|${timezone}|${language}|${platform}`
  const fingerprintHash = CryptoJS.SHA256(fingerprintString).toString()

  return fingerprintHash
}

export async function submitVote(voteData) {
  try {
    const response = await api.post('/vote', voteData)
    return response.data
  } catch (error) {
    throw error
  }
}

export async function getCandidates() {
  try {
    const response = await api.get('/candidates')
    return response.data
  } catch (error) {
    throw error
  }
}

export default api

