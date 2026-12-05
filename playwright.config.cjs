const {defineConfig}=require('@playwright/test');
module.exports=defineConfig({
  testDir:'./tests',
  reporter:[['list'],['html',{open:'never'}]],
  use:{trace:'retain-on-failure',screenshot:'only-on-failure'},
  webServer:[
    {command:'python app.py --port 8000 --audit-db test-results/buggy.db',url:'http://127.0.0.1:8000',reuseExistingServer:false},
    {command:'python app.py --fixed --port 8001 --audit-db test-results/fixed.db',url:'http://127.0.0.1:8001',reuseExistingServer:false}
  ]
});
