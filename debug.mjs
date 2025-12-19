import fs from 'fs';
console.log('Args:', process.argv);
console.log('Files:', fs.readdirSync('.').filter(f => f.includes('embeddings')));
console.log('import.meta.url:', import.meta.url);
console.log('process.argv[1]:', process.argv[1]);
console.log('Comparison:', import.meta.url === ile://);

