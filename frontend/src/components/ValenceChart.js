import { Card, CardContent, Typography } from '@mui/material';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

function ValenceChart({ data }) {
  const chartData = (data || []).slice(-90);

  return (
    <Card>
      <CardContent>
        <Typography gutterBottom variant="h6">
          Valence Score Trend
        </Typography>
        <ResponsiveContainer height={320} width="100%">
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" minTickGap={24} />
            <YAxis dataKey="valence_score" domain={[0, 100]} />
            <Tooltip />
            <Line
              dataKey="valence_score"
              dot={false}
              stroke="#1565c0"
              strokeWidth={2}
              type="monotone"
            />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}

export default ValenceChart;
