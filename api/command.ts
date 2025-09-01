import { GuardianCommand } from '../types';

export const config = {
  runtime: 'edge',
};

export default async function handler(req: Request) {
  if (req.method !== 'POST') {
    return new Response('Method Not Allowed', { status: 405 });
  }

  try {
    const { command, args } = await req.json();
    
    // Validate command
    if (!command) {
      return new Response(JSON.stringify({ message: 'Command is required' }), { 
        status: 400,
        headers: { 'Content-Type': 'application/json' }
      });
    }

    // Process command
    let response;
    switch (command) {
      case GuardianCommand.SET_SYSTEM_STATUS:
        response = { status: 'success', newStatus: args.status };
        break;
      case GuardianCommand.SET_AUTONOMOUS_MODE:
        response = { status: 'success', autonomousMode: args.enabled };
        break;
      case GuardianCommand.RUN_DIAGNOSTIC:
        response = { status: 'success', testName: args.testName };
        break;
      default:
        response = { status: 'success', command, args };
    }

    return new Response(JSON.stringify(response), {
      headers: {
        'Content-Type': 'application/json',
      },
    });

  } catch (error) {
    console.error('Error in command handler:', error);
    return new Response(JSON.stringify({ message: 'Internal server error' }), { 
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
}
