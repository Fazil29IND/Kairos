use tower::Layer;
use vercel_runtime::{Error, axum::VercelLayer, run};

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(VercelLayer::new().layer(kairos_core::router())).await
}
