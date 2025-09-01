import { ReadableStream } from 'stream/web';
import { SystemStatusEnum } from '../types';

export const config = {
  runtime: 'edge',
};

export default async function handler(req: Request) {
  if (req.method !== 'GET') {
    return new Response('Method Not Allowed', { status: 405 });
  }

  const stream = new ReadableStream({
    start(controller) {
      // Send initial state with active agent monitoring
      const initialState = {
        type: 'full_state_sync',
        payload: {
          systemStatus: SystemStatusEnum.ACTIVE,
          services: [
            {name: "goose", status: "HEALTHY", uptime: "02:15:33"},
            {name: "aura", status: "MONITORING", uptime: "01:45:22"},
            {name: "fintech_architect", status: "ACTIVE", uptime: "03:22:11"},
            {name: "security_guardian", status: "HEALTHY", uptime: "24:00:00"},
            {name: "consul_agent", status: "MONITORING", uptime: "00:01:15"}
          ],
          testDefinitions: [],
          testResults: {},
          defenseProtocols: [
            {id: "1", name: "Agent Health Check", status: "ACTIVE", description: "Monitoring all agent connections"}
          ],
          serviceMetrics: {
            "goose": [{value: 95, time: new Date().toISOString()}],
            "consul_agent": [{value: 100, time: new Date().toISOString()}]
          },
          precogEchos: [],
          complianceChecks: [
            {id: "1", name: "Agent Authorization", status: "PASSED", lastCheck: new Date().toISOString()}
          ],
          chatHistory: [
            {id: 1, author: "SYSTEM_ACTION", text: "SOVR Empire agents online and monitoring", timestamp: new Date()}
          ],
          isAutonomous: true
        }
      };

      controller.enqueue(`data: ${JSON.stringify(initialState)}\n\n`);

      // Send heartbeat every 30 seconds
      const heartbeat = setInterval(() => {
        controller.enqueue(`: heartbeat\n\n`);
      }, 30000);

      // Cleanup on close
      return () => {
        clearInterval(heartbeat);
      };
    }
  });

  return new Response(stream, {
    headers: {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache',
      'Connection': 'keep-alive',
    },
  });
}
