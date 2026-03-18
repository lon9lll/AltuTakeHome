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

function toHours(minutes) {
  if (minutes === null || minutes === undefined) {
    return '--';
  }
  return `${(Number(minutes) / 60).toFixed(2)} h`;
}

function DigitalMetricsTable({ rows }) {
  return (
    <Card>
      <CardContent>
        <Typography gutterBottom variant="h6">
          Digital Metrics
        </Typography>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Date</TableCell>
                <TableCell>Wake to First Screen</TableCell>
                <TableCell>Mid Sleep Phone Use</TableCell>
                <TableCell>Doomscroll Sessions</TableCell>
                <TableCell>Social Media Minutes</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map((row) => (
                <TableRow key={row.date}>
                  <TableCell>{row.date}</TableCell>
                  <TableCell>{toHours(row.wake_to_first_screen_minutes)}</TableCell>
                  <TableCell>{toHours(row.mid_sleep_phone_use_minutes)}</TableCell>
                  <TableCell>{formatNumber(row.doomscroll_sessions)}</TableCell>
                  <TableCell>{toHours(row.social_media_minutes_total)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </CardContent>
    </Card>
  );
}

export default DigitalMetricsTable;
