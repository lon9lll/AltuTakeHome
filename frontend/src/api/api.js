import axios from 'axios';

const apiClient = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 10000,
});

export async function fetchValenceTrend() {
  const response = await apiClient.get('/valence/trend');
  return response.data;
}

export async function fetchBodyMetrics() {
  const response = await apiClient.get('/metrics/body');
  return response.data;
}

export async function fetchDigitalMetrics() {
  const response = await apiClient.get('/metrics/digital');
  return response.data;
}

export async function fetchSocialBreakdown() {
  const response = await apiClient.get('/metrics/social-breakdown');
  return response.data;
}

export async function fetchSummary() {
  const response = await apiClient.get('/dashboard/summary');
  return response.data;
}
