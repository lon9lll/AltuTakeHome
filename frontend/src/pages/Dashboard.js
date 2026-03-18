import { useEffect, useMemo, useState } from 'react';
import {
  Card,
  CardContent,
  Container,
  Grid,
  Stack,
  Typography,
} from '@mui/material';

import {
  fetchBodyMetrics,
  fetchDigitalMetrics,
  fetchSocialBreakdown,
  fetchSummary,
  fetchValenceTrend,
} from '../api/api';
import BodyMetricsTable from '../components/BodyMetricsTable';
import DigitalMetricsTable from '../components/DigitalMetricsTable';
import SocialBreakdownChart from '../components/SocialBreakdownChart';
import ValenceChart from '../components/ValenceChart';

function formatSummaryValue(value) {
  if (value === null || value === undefined) {
    return '--';
  }
  return Number(value).toFixed(2).replace(/\.00$/, '');
}

function formatHoursSummaryValue(minutes) {
  if (minutes === null || minutes === undefined) {
    return '--';
  }
  return `${(Number(minutes) / 60).toFixed(1)} h`;
}

function SummaryCard({ title, value }) {
  return (
    <Card>
      <CardContent>
        <Typography color="text.secondary" variant="body2">
          {title}
        </Typography>
        <Typography sx={{ mt: 1 }} variant="h4">
          {value}
        </Typography>
      </CardContent>
    </Card>
  );
}

function Dashboard() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [summary, setSummary] = useState(null);
  const [valenceTrend, setValenceTrend] = useState([]);
  const [bodyMetrics, setBodyMetrics] = useState([]);
  const [digitalMetrics, setDigitalMetrics] = useState([]);
  const [socialBreakdown, setSocialBreakdown] = useState([]);

  useEffect(() => {
    async function loadDashboard() {
      try {
        setLoading(true);
        setError(false);

        const [
          summaryResponse,
          valenceResponse,
          bodyResponse,
          digitalResponse,
          socialResponse,
        ] = await Promise.all([
          fetchSummary(),
          fetchValenceTrend(),
          fetchBodyMetrics(),
          fetchDigitalMetrics(),
          fetchSocialBreakdown(),
        ]);

        setSummary(summaryResponse);
        setValenceTrend(valenceResponse);
        setBodyMetrics(bodyResponse);
        setDigitalMetrics(digitalResponse);
        setSocialBreakdown(socialResponse);
      } catch (loadError) {
        setError(true);
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, []);

  const summaryCards = useMemo(
    () => [
      {
        title: 'Latest Valence Score',
        value: formatSummaryValue(summary?.latest_valence_score),
      },
      {
        title: 'Avg Sleep Duration',
        value: formatHoursSummaryValue(summary?.average_sleep_duration_minutes),
      },
      {
        title: 'Avg Steps',
        value: formatSummaryValue(summary?.average_daily_steps),
      },
      {
        title: 'Avg Social Media Minutes',
        value: formatSummaryValue(summary?.average_social_media_minutes),
      },
    ],
    [summary],
  );

  if (loading) {
    return (
      <Container maxWidth="xl" sx={{ py: 6 }}>
        <Typography>Loading...</Typography>
      </Container>
    );
  }

  if (error) {
    return (
      <Container maxWidth="xl" sx={{ py: 6 }}>
        <Typography>Failed to load data</Typography>
      </Container>
    );
  }

  return (
    <Container maxWidth="xl" sx={{ py: 6 }}>
      <Stack spacing={4}>
        <Stack spacing={1}>
          <Typography variant="h3">Health & Digital Metrics Dashboard</Typography>
          <Typography color="text.secondary" variant="body1">
            Daily body metrics, digital behavior, and valence trend from the FastAPI backend.
          </Typography>
        </Stack>

        <Grid container spacing={3}>
          {summaryCards.map((card) => (
            <Grid item key={card.title} md={3} sm={6} xs={12}>
              <SummaryCard title={card.title} value={card.value} />
            </Grid>
          ))}
        </Grid>

        <ValenceChart data={valenceTrend} />

        <Grid container spacing={3}>
          <Grid item xs={12}>
            <BodyMetricsTable rows={bodyMetrics} />
          </Grid>
          <Grid item xs={12}>
            <DigitalMetricsTable rows={digitalMetrics} />
          </Grid>
          <Grid item xs={12}>
            <SocialBreakdownChart rows={socialBreakdown} />
          </Grid>
        </Grid>
      </Stack>
    </Container>
  );
}

export default Dashboard;
