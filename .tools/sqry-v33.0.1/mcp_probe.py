import json, os, subprocess
exe = os.path.abspath(r'.tools\sqry-v33.0.1\unpacked\sqry-mcp.exe')
env = os.environ.copy(); env.pop('SQRY_MCP_WORKSPACE_ROOT', None); env['SQRY_REDACTION_PRESET'] = 'relative'
requests = [
 {'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'engos-probe','version':'0.1'}}},
 {'jsonrpc':'2.0','method':'notifications/initialized'},
 {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'get_index_status','arguments':{'path':'.'}}},
]
try:
 result = subprocess.run([exe,'--no-daemon'], input=''.join(json.dumps(x)+'\n' for x in requests), text=True, capture_output=True, env=env, cwd=os.getcwd(), timeout=20)
 print('exit=',result.returncode); print('stdout=',result.stdout[:5000]); print('stderr=',result.stderr[:2500])
except subprocess.TimeoutExpired as e: print('timeout; stdout=',(e.stdout or b'')[:5000]); print('stderr=',(e.stderr or b'')[:2500])
