import {
  Card,
  CardContent,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';

function formatNumber(value) {
  if (value === null || value === undefined) {
    return '--';
  }
  return Number(value).toFixed(2).replace(/\.00$/, '');
}

function formatHours(minutes) {
  if (minutes === null || minutes === undefined) {
    return '--';
  }
  return `${(Number(minutes) / 60).toFixed(1)} h`;
}

function BodyMetricsTable({ rows }) {
  return (
    <Card>
      <CardContent>
        <Typography gutterBottom variant="h6">
          Body Metrics
        </Typography>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Date</TableCell>
                <TableCell>Sleep Duration</TableCell>
                <TableCell>Steps</TableCell>
                <TableCell>Active Energy</TableCell>
                <TableCell>Exercise Minutes</TableCell>
                <TableCell>Resting HR</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map((row) => (
                <TableRow key={row.date}>
                  <TableCell>{row.date}</TableCell>
                  <TableCell>{formatHours(row.sleep_duration_minutes)}</TableCell>
                  <TableCell>{formatNumber(row.step_count)}</TableCell>
                  <TableCell>{formatNumber(row.active_energy_kcal)}</TableCell>
                  <TableCell>{formatNumber(row.exercise_minutes)}</TableCell>
                  <TableCell>{formatNumber(row.resting_heart_rate)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </CardContent>
    </Card>
  );
}

export default BodyMetricsTable;
