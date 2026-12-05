//! Numeric inference only. Artifacts, evaluation and rendering belong to the host.
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::{
    env,
    error::Error,
    fs::File,
    io::{self, Read},
    process::ExitCode,
};

const CHECKPOINT_LIMIT: u64 = 2_000_000;
const INPUT_LIMIT: u64 = 150_000;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Checkpoint {
    schema: String,
    heads: Heads,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SpecialistCheckpoint {
    schema: String,
    specialist: String,
    layers: Vec<Layer>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Heads {
    designer: Vec<Layer>,
    critic: Vec<Layer>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Layer {
    weights: Vec<Vec<f32>>,
    bias: Vec<f32>,
}

fn limited(stream: impl Read, limit: u64) -> Result<Vec<u8>, Box<dyn Error>> {
    let mut bytes = Vec::new();
    stream.take(limit + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err("input exceeds size limit".into());
    }
    Ok(bytes)
}

fn validate(layers: &[Layer], widths: &[usize]) -> Result<(), &'static str> {
    if layers.len() + 1 != widths.len() {
        return Err("unexpected layer count");
    }
    for (layer, dims) in layers.iter().zip(widths.windows(2)) {
        let [input, output] = [dims[0], dims[1]];
        if layer.weights.len() != input
            || layer.bias.len() != output
            || layer.weights.iter().any(|row| row.len() != output)
            || layer
                .weights
                .iter()
                .flatten()
                .chain(&layer.bias)
                .any(|v| !(-1000.0..=1000.0).contains(v))
        {
            return Err("invalid network parameters");
        }
    }
    Ok(())
}

fn forward(mut row: Vec<f32>, layers: &[Layer]) -> Vec<f32> {
    for (index, layer) in layers.iter().enumerate() {
        let mut next = layer.bias.clone();
        for (feature, weights) in row.iter().zip(&layer.weights) {
            for (out, weight) in next.iter_mut().zip(weights) {
                *out += feature * weight;
            }
        }
        for out in &mut next {
            *out = if index + 1 == layers.len() {
                1.0 / (1.0 + (-out.clamp(-30.0, 30.0)).exp())
            } else {
                out.max(0.0)
            };
        }
        row = next;
    }
    row
}

fn load_layers(bytes: &[u8], head: &str) -> Result<(Vec<Layer>, usize), Box<dyn Error>> {
    if matches!(head, "designer" | "critic") {
        let checkpoint: Checkpoint = serde_json::from_slice(bytes)?;
        if checkpoint.schema != "phidesign.mlp.f32.v1" {
            return Err("unsupported checkpoint format".into());
        }
        validate(&checkpoint.heads.designer, &[32, 64, 64, 14])?;
        validate(&checkpoint.heads.critic, &[13, 24, 1])?;
        return Ok(if head == "designer" {
            (checkpoint.heads.designer, 32)
        } else {
            (checkpoint.heads.critic, 13)
        });
    }

    let (input, output) = match head {
        "architect" => (8, 4),
        "composer" => (6, 24),
        "engineer" => (3, 2),
        "animator" => (8, 15),
        "sculptor" => (5, 8),
        "developer" => (18, 8),
        "scientist" => (5, 3),
        "orchestrator" => (21, 5),
        _ => return Err("unknown network head".into()),
    };
    let checkpoint: SpecialistCheckpoint = serde_json::from_slice(bytes)?;
    if checkpoint.schema != "phibot.foundry.mlp.f32.v1" || checkpoint.specialist != head {
        return Err("specialist checkpoint identity mismatch".into());
    }
    validate(&checkpoint.layers, &[input, 48, 48, output])?;
    Ok((checkpoint.layers, input))
}

fn run() -> Result<(), Box<dyn Error>> {
    let [path, pin, head] = env::args_os()
        .skip(1)
        .collect::<Vec<_>>()
        .try_into()
        .map_err(|_| "usage: phidesigner-native WEIGHTS SHA256 HEAD")?;
    let bytes = limited(File::open(path)?, CHECKPOINT_LIMIT)?;
    if pin.to_str() != Some(&format!("{:x}", Sha256::digest(&bytes))) {
        return Err("checkpoint fingerprint mismatch".into());
    }
    let head = head.to_str().ok_or("invalid head name")?;
    let (layers, input_size) = load_layers(&bytes, head)?;
    let rows: Vec<Vec<f32>> = serde_json::from_slice(&limited(io::stdin().lock(), INPUT_LIMIT)?)?;
    if rows.is_empty()
        || rows.len() > 256
        || rows.iter().any(|row| {
            row.len() != input_size || row.iter().any(|v| !(-8.0..=8.0).contains(v))
        })
    {
        return Err("invalid feature matrix".into());
    }
    let outputs: Vec<_> = rows.into_iter().map(|row| forward(row, &layers)).collect();
    serde_json::to_writer(io::stdout().lock(), &outputs)?;
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}
