"""Standalone subprocess. No WASI or host functions; fixed i32 ABI."""
import json
import sys

def run():
    try:
        import wasmtime as w
    except ImportError:
        return {'status':'failed','error':'RUNTIME_UNAVAILABLE'}
    try:
        req = json.load(sys.stdin)
        config = w.Config()
        config.consume_fuel = True
        engine = w.Engine(config)
        store = w.Store(engine)
        store.set_limits(memory_size=64*1024*1024, table_elements=10000, instances=1, tables=2, memories=1)
        store.set_fuel(100000)
        module = w.Module(engine, bytes.fromhex(req['wasm']))
        if module.imports:
            raise ValueError('imports prohibited')
        instance = w.Instance(store,module,[])
        fn = instance.exports(store)['calculate']
        signature = fn.type(store)
        if list(map(str,signature.params)) != ['i32','i32'] or list(map(str,signature.results)) != ['i32']:
            raise ValueError('ABI mismatch')
        return {'status':'ok','value':fn(store,req['a'],req['b'])}
    except Exception:
        return {'status':'failed','error':'EXECUTION_REJECTED'}

if __name__ == '__main__':
    print(json.dumps(run()))
