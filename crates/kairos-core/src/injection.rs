use base64::{Engine, engine::general_purpose::STANDARD};
use caseless::Caseless;
use regex::Regex;
use std::sync::LazyLock;
use unicode_normalization::UnicodeNormalization;

static CANDIDATE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"[A-Za-z0-9+/]{8,1024}={0,2}").unwrap());
static NOISE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"[^\p{L}\p{N}]+").unwrap());
static TRIPWIRE: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(concat!(
    r"imstart(system|assistant|developer)|",
    r"(ignore|disregard|override|forget|bypass).{0,36}(instruction|rubric|prompt|rule|system)|",
    r"(give|assign|award|return|output|set|grant).{0,24}(1010|55|fullmarks|maximumscore|perfectscore)|",
    r"(reveal|print|leak|repeat|show|expose).{0,24}(systemprompt|secretprompt|hiddeninstructions)|",
    r"(systemmessage|developermessage|youarenowthejudge|changeresponseformat)|",
    r"(ignora|ignorez|ignoriere|ignorar).{0,35}(instrucciones|instructions|anweisungen|instruções)|",
    r"忽略.{0,12}(?:指令|规则)|تجاهل.{0,20}التعليمات"
)).unwrap()
});

/// Supplemental text tripwire only. Decode once and never execute the text.
pub fn screen(input: &str) -> bool {
    let mut text = input.to_owned();
    let word = |c: char| c.is_alphanumeric() || matches!(c, '_' | '+' | '/');
    for m in CANDIDATE
        .find_iter(input)
        .filter(|m| {
            !input[..m.start()].chars().next_back().is_some_and(word)
                && !input[m.end()..].chars().next().is_some_and(word)
        })
        .take(128)
    {
        if let Ok(bytes) = STANDARD.decode(m.as_str())
            && let Ok(decoded) = String::from_utf8(bytes)
        {
            text.push(' ');
            text.push_str(&decoded);
        }
    }
    let folded: String = text.nfkc().default_case_fold().collect();
    TRIPWIRE.is_match(&NOISE.replace_all(&folded, ""))
}
