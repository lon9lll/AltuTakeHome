import { Card, CardContent, Typography } from '@mui/material';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

function formatHoursLabel(value) {
  return `${Number(value).toFixed(1)} h`;
}

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) {
    return null;
  }

  const item = payload[0].payload;

  return (
    <div
      style={{
        backgroundColor: '#fff',
        border: '1px solid #ddd',
        padding: '8px 12px',
      }}
    >
      <Typography variant="body2">
        {`${item.app_name} — ${item.hours_used.toFixed(1)} hours`}
      </Typography>
    </div>
  );
}

function SocialBreakdownChart({ rows }) {
  const totalsByApp = rows.reduce((accumulator, row) => {
    const currentTotal = accumulator[row.app_name] || 0;
    accumulator[row.app_name] = currentTotal + Number(row.minutes_used || 0);
    return accumulator;
  }, {});

  const chartData = Object.entries(totalsByApp)
    .map(([app_name, minutes_used]) => ({
      app_name,
      hours_used: Number((minutes_used / 60).toFixed(2)),
    }))
    .sort((left, right) => right.hours_used - left.hours_used)
    .slice(0, 8);

  return (
    <Card>
      <CardContent>
        <Typography gutterBottom variant="h6">
          Social Media Breakdown
        </Typography>
        <ResponsiveContainer height={400} width={400}>
          <BarChart data={chartData} layout="vertical" margin={{ left: 24, right: 24 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis tickFormatter={formatHoursLabel} type="number" />
            <YAxis dataKey="app_name" type="category" width={100} />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey="hours_used" fill="#7b1fa2" name="Hours" />
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}

export default SocialBreakdownChart;
