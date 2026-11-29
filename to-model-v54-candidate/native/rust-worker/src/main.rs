use serde::Deserialize;
use std::io::{self, Read};
use wasmtime::{Config, Engine, Instance, Module, Store, StoreLimits, StoreLimitsBuilder};
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request { wasm: String, a: i32, b: i32 }
fn run() -> Result<i32, Box<dyn std::error::Error>> {
    let mut input = Vec::new();
    io::stdin().take(2_100_001).read_to_end(&mut input)?;
    if input.len() > 2_100_000 { return Err("input limit".into()); }
    let q: Request = serde_json::from_slice(&input)?;
    eprintln!("input.validated");
    let code = hex::decode(q.wasm)?;
    if code.len() > 1_048_576 { return Err("module limit".into()); }
    let mut config = Config::new();
    config.consume_fuel(true);
    let engine = Engine::new(&config)?;
    let module = Module::new(&engine, code)?;
    eprintln!("module.compiled");
    if module.imports().next().is_some() { return Err("imports forbidden".into()); }
    eprintln!("imports.checked");
    let limits = StoreLimitsBuilder::new().memory_size(64 * 1024 * 1024).table_elements(10_000).instances(1).tables(2).memories(1).build();
    let mut store: Store<StoreLimits> = Store::new(&engine, limits);
    store.limiter(|s| s);
    store.set_fuel(100_000)?;
    eprintln!("limits.configured");
    let instance = Instance::new(&mut store, &module, &[])?;
    eprintln!("instance.created");
    let f = instance.get_typed_func::<(i32,i32),i32>(&mut store, "calculate")?;
    let value = f.call(&mut store, (q.a,q.b))?;
    eprintln!("execution.completed");
    Ok(value)
}
fn main() { let r = match run() { Ok(v) => serde_json::json!({"status":"ok","value":v}), Err(_) => { eprintln!("execution.rejected"); serde_json::json!({"status":"failed","error":"EXECUTION_REJECTED"}) } }; println!("{}",r); }
