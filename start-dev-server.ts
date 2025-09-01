import { spawn } from 'child_process';
import * as readline from 'readline';
import { exec } from 'child_process';

// Handle process termination
process.on('SIGINT', () => {
  console.log('\nReceived SIGINT (Ctrl+C). Cleaning up...');
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('\nReceived SIGTERM. Cleaning up...');
  process.exit(0);
});

process.on('uncaughtException', (error) => {
  console.error('Uncaught Exception:', error);
  process.exit(1);
});

process.on('unhandledRejection', (reason, promise) => {
  console.error('Unhandled Rejection at:', promise, 'reason:', reason);
  process.exit(1);
});

// Parse command line arguments
const args = process.argv.slice(2);
const noBrowser = args.includes('--no-browser');

interface ViteServerInfo {
  url: string;
  networkUrl: string | null;
}

async function startDevServer(port?: number, retryCount = 0): Promise<ViteServerInfo> {
  const MAX_RETRIES = 5;
  const INITIAL_PORT = 5173;

  if (retryCount >= MAX_RETRIES) {
    throw new Error(`Failed to find an available port after ${MAX_RETRIES} attempts`);
  }

  return new Promise((resolve, reject) => {
    // Build the npm command
    const args = ['run', 'dev'];
    if (port) {
      args.push('--', '--port', port.toString());
    }

    // Start the dev server process
    const serverProcess = spawn('npm', args, {
      stdio: ['inherit', 'pipe', 'pipe']
    });

    let serverInfo: ViteServerInfo = {
      url: '',
      networkUrl: null
    };

    // Create readline interface for stdout
    const rl = readline.createInterface({
      input: serverProcess.stdout!,
      crlfDelay: Infinity
    });

    // Create readline interface for stderr
    const errRl = readline.createInterface({
      input: serverProcess.stderr!,
      crlfDelay: Infinity
    });

    // Listen for server output
    rl.on('line', (line) => {
      // Look for local URL
      const localMatch = line.match(/Local:\s+(http:\/\/[^\s]+)/);
      if (localMatch) {
        serverInfo.url = localMatch[1];
      }

      // Look for network URL
      const networkMatch = line.match(/Network:\s+(http:\/\/[^\s]+)/);
      if (networkMatch) {
        serverInfo.networkUrl = networkMatch[1];
      }

      // If we have the local URL, consider the server ready
      if (serverInfo.url) {
        resolve(serverInfo);
      }
    });

    // Handle error output
    errRl.on('line', (line) => {
      // Check for port conflict
      if (line.includes('EADDRINUSE') || line.includes('port is already in use')) {
        const currentPort = port || 5173;
        const newPort = currentPort + 1;
        console.log(`\nPort ${currentPort} is in use. Trying port ${newPort}...`);
        
        // Close the current process
        serverProcess.kill();
        
        // Try again with new port
        startDevServer(newPort)
          .then(resolve)
          .catch(reject);
      } else if (line.includes('ERR_MODULE_NOT_FOUND')) {
        reject(new Error('Missing dependencies detected. Please run npm install first.'));
      } else if (line.includes('ERR_NETWORK')) {
        reject(new Error('Network error occurred. Please check your internet connection.'));
      } else {
        console.error(`Error: ${line}`);
      }
    });

    // Handle process errors
    serverProcess.on('error', (error) => {
      reject(new Error(`Failed to start dev server: ${error.message}`));
    });

    // Handle unexpected exit
    serverProcess.on('exit', (code) => {
      if (code !== null && code !== 0 && !serverInfo.url) {
        reject(new Error(`Dev server exited with code ${code}`));
      }
    });
  });
}

// Start the server and handle the result
console.log('Starting Vite development server...');
startDevServer()
  .then((serverInfo) => {
    console.log('\nDevelopment server is ready!');
    console.log(`Local URL: ${serverInfo.url}`);
    if (serverInfo.networkUrl) {
      console.log(`Network URL: ${serverInfo.networkUrl}`);
    }

    // Launch browser after a short delay if not disabled
    if (!noBrowser) {
      console.log('\nLaunching browser in 2 seconds...');
      setTimeout(() => {
        exec(`Start-Process "${serverInfo.url}"`, { shell: 'powershell' }, (error) => {
          if (error) {
            console.error('Failed to open browser:', error.message);
          } else {
            console.log('Browser launched successfully!');
          }
        });
      }, 2000); // 2 second delay
    }
  })
  .catch((error) => {
    console.error('\nFailed to start development server:', error.message);
    console.log('\nTroubleshooting suggestions:');
    console.log('1. Ensure all dependencies are installed (run npm install)');
    console.log('2. Check if another process is using the required ports');
    console.log('3. Verify your internet connection if using network features');
    console.log('4. Check system resources (memory/CPU usage)');
    console.log('5. Try clearing the npm cache (npm cache clean --force)');
    process.exit(1);
  });
