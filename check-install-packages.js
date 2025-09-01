import fs from 'fs';
import path from 'path';
import { spawn } from 'child_process';
import readline from 'readline';
import { fileURLToPath } from 'url';
import { dirname } from 'path';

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

// Get current directory
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// ANSI color codes for status messages
const colors = {
    info: '\x1b[36m',    // Cyan
    success: '\x1b[32m', // Green
    error: '\x1b[31m',   // Red
    reset: '\x1b[0m'     // Reset
};

function log(message, type = 'info') {
    const color = colors[type] || colors.info;
    console.log(`${color}${message}${colors.reset}`);
}

function checkNodeModules() {
    try {
        const nodeModulesPath = path.join(process.cwd(), 'node_modules');
        return fs.existsSync(nodeModulesPath);
    } catch (error) {
        log('Error checking node_modules directory:', 'error');
        log(error.message, 'error');
        return false;
    }
}

function checkPackageJson() {
    try {
        const packageJsonPath = path.join(process.cwd(), 'package.json');
        if (!fs.existsSync(packageJsonPath)) {
            throw new Error('package.json not found');
        }
        const packageJson = JSON.parse(fs.readFileSync(packageJsonPath, 'utf8'));
        return true;
    } catch (error) {
        if (error.message === 'package.json not found') {
            log('Error: package.json not found in current directory', 'error');
        } else {
            log('Error reading package.json:', 'error');
            log(error.message, 'error');
        }
        return false;
    }
}

async function installPackages() {
    const MAX_RETRIES = 3;
    let retryCount = 0;

    while (retryCount < MAX_RETRIES) {
        try {
            return await attemptInstall();
        } catch (error) {
            retryCount++;
            if (retryCount < MAX_RETRIES) {
                const waitTime = retryCount * 5000; // Exponential backoff
                log(`Installation attempt ${retryCount} failed. Retrying in ${waitTime/1000} seconds...`, 'info');
                await new Promise(resolve => setTimeout(resolve, waitTime));
            } else {
                throw error;
            }
        }
    }
}

function attemptInstall() {
    return new Promise((resolve, reject) => {
        log('Starting npm package installation...');
        
        // Use npm install with progress indicators
        const npmCommand = process.platform === 'win32' ? 'npm.cmd' : 'npm';
        const npmInstall = spawn(npmCommand, ['install', '--progress=true'], {
            stdio: ['inherit', 'pipe', 'pipe'],
            shell: true
        });

        // Handle stdout
        npmInstall.stdout.on('data', (data) => {
            const output = data.toString();
            // Check for common npm warning patterns
            if (output.includes('npm WARN')) {
                log(output.trim(), 'info');
            } else {
                readline.clearLine(process.stdout, 0);
                readline.cursorTo(process.stdout, 0);
                process.stdout.write(data);
            }
        });

        // Handle stderr (npm progress and warnings typically go here)
        npmInstall.stderr.on('data', (data) => {
            readline.clearLine(process.stdout, 0);
            readline.cursorTo(process.stdout, 0);
            process.stdout.write(data);
        });

        // Handle completion
        npmInstall.on('close', (code) => {
            if (code === 0) {
                log('Package installation completed successfully!', 'success');
                resolve();
            } else {
                log(`Package installation failed with code ${code}`, 'error');
                reject(new Error(`npm install failed with code ${code}`));
            }
        });

        // Handle process errors
        npmInstall.on('error', (error) => {
            log(`Failed to start npm install: ${error.message}`, 'error');
            reject(error);
        });
    });
}

async function main() {
    try {
        // Check for package.json first
        if (!checkPackageJson()) {
            process.exit(1);
        }
        if (checkNodeModules()) {
            log('node_modules directory already exists', 'success');
            return;
        }

        log('node_modules directory not found. Installing packages...');
        await installPackages();
        
    } catch (error) {
        log('Error during package installation:', 'error');
        log(error.message, 'error');
        log('\nTroubleshooting tips:', 'info');
        log('1. Check your internet connection');
        log('2. Verify package.json exists and is valid');
        log('3. Clear npm cache: npm cache clean --force');
        log('4. Try removing package-lock.json and try again');
        log('5. Check for system memory issues');
        log('6. Verify npm registry is accessible (npm config get registry)');
        log('7. Check for write permissions in the directory');
        if (error.message.includes('ENOENT')) {
            log('\nError: npm command not found. Please install Node.js and npm:', 'error');
            log('Visit: https://nodejs.org/en/download/', 'info');
        } else if (error.message.includes('EACCES')) {
            log('\nError: Permission denied. Try running with elevated privileges:', 'error');
            log('Windows: Run as Administrator', 'info');
            log('Unix: Use sudo', 'info');
        } else if (error.message.includes('ETIMEDOUT') || error.message.includes('ENETUNREACH')) {
            log('\nError: Network issue detected. Please check:', 'error');
            log('1. Your internet connection');
            log('2. Proxy settings (npm config get proxy)');
            log('3. Firewall settings');
        }
        process.exit(1);
    }
}

// Run the script
main();
