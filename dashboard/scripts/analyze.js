// Helper script to run Python analyzer from npm
import { execSync } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.join(__dirname, '../..');

const args = process.argv.slice(2);
const projectPath = args[0] || '../../Project1';

console.log('🔍 Running analyzer on:', projectPath);

try {
  execSync(
    `python ${path.join(projectRoot, 'analyzer/main.py')} ${projectPath} --output ${path.join(__dirname, '../public/report.json')}`,
    { stdio: 'inherit', cwd: projectRoot }
  );
  console.log('\n✅ Analysis complete! Run "npm run dev" to view results.');
} catch (error) {
  console.error('❌ Analysis failed');
  process.exit(1);
}
