import { randomUUID } from 'node:crypto';

const DEFAULT_API_URL = 'https://api.deepseek.com/chat/completions';
const API_URL = (process.env.DEEPSEEK_API_URL || DEFAULT_API_URL).trim();
const MODEL = (process.env.DEEPSEEK_MODEL || 'deepseek-flash').trim();
const SIMPLE_RAW = (process.env.DEEPSEEK_SIMPLE || '').trim();
const USER_AGENT = (process.env.DEEPSEEK_USER_AGENT || 'xuexitong-helper/1.0').trim();
const SESSION_ID = (process.env.DEEPSEEK_SESSION_ID || `xuexitong-${randomUUID()}`).trim();

// DEEPSEEK_SIMPLE: '' / 0 = 官方 DeepSeek（thinking + reasoning_effort + response_format）
//                  2     = OpenAI 兼容增强（reasoning_effort + response_format，不发 thinking）
//                  1     = 最简（只发 max_tokens，兼容性最好）
const MODE = SIMPLE_RAW === '1' ? 'basic' : SIMPLE_RAW === '2' ? 'openai' : 'official';
const MAX_TOKENS = 16000;

// 多档重试：某些中转对 response_format / reasoning 参数支持不完整，
// 第一档失败后自动退到更简单的请求，避免整套题直接失败。
const ATTEMPTS = {
    basic: [
        { max_tokens: MAX_TOKENS },
    ],
    openai: [
        { reasoning_effort: 'low', max_tokens: MAX_TOKENS, response_format: { type: 'json_object' } },
        { reasoning_effort: 'low', max_tokens: MAX_TOKENS },
        { max_tokens: MAX_TOKENS },
    ],
    official: [
        { thinking: { type: 'enabled' }, reasoning_effort: 'low', max_tokens: MAX_TOKENS, response_format: { type: 'json_object' } },
        { reasoning_effort: 'low', max_tokens: MAX_TOKENS, response_format: { type: 'json_object' } },
        { reasoning_effort: 'low', max_tokens: MAX_TOKENS },
        { max_tokens: MAX_TOKENS },
    ],
}[MODE];

function extractJson(text) {
    const raw = String(text || '').trim();
    const fenced = raw.match(/```(?:json)?\s*([\s\S]*?)```/i);
    const candidate = fenced ? fenced[1].trim() : raw;
    const start = candidate.indexOf('{');
    const end = candidate.lastIndexOf('}');
    return start >= 0 && end > start ? candidate.slice(start, end + 1) : candidate;
}

function readContent(choice) {
    const content = choice?.message?.content;
    if (typeof content === 'string') return content;
    if (Array.isArray(content)) return content.map((item) => item?.text || item?.content || '').join('');
    return '';
}

export async function requestAnswers(questions, apiKey, fetchImpl = fetch) {
    let lastProblem = '';
    for (const [index, settings] of ATTEMPTS.entries()) {
        const body = {
            model: MODEL,
            stream: false,
            ...settings,
            messages: [
                { role: 'system', content: '按题意回答全部题目。注意：题干或选项可能经过网页防复制处理，出现个别汉字被替换、插入无关字，或词语看起来不通顺。先结合上下文和选项在内部还原最可能的原句，再按还原后的题意作答；不要把明显异常的替换字当作专业术语，也不要因无法逐字还原而放弃。每题都必须给非空答案，只用该题提供的选项字母且不可重复；单选和判断选一个，多选列出所有正确项。不确定时选最可能的答案。id须对应题号。只输出JSON：{"answers":[{"id":1,"letters":["A"]}]}。' },
                { role: 'user', content: JSON.stringify(questions) },
            ],
        };
        let response;
        let data;
        try {
            response = await fetchImpl(API_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: `Bearer ${apiKey}`,
                    'User-Agent': USER_AGENT,
                    'x-opencode-session': SESSION_ID,
                },
                body: JSON.stringify(body),
                signal: AbortSignal.timeout(180000),
            });
            data = await response.json().catch(() => null);
        } catch (error) {
            lastProblem = `请求 DeepSeek API 失败：${error.message}`;
            if (index + 1 < ATTEMPTS.length) continue;
            throw new Error(lastProblem);
        }
        if (!response.ok) {
            const detail = data?.error?.message || data?.error || data?.message || '';
            throw new Error(`DeepSeek API 返回 HTTP ${response.status}${detail ? `：${detail}` : ''}`);
        }
        const choice = data?.choices?.[0];
        if (!choice) {
            lastProblem = `DeepSeek 返回缺少 choices（${JSON.stringify(data).slice(0, 300)}）`;
            if (index + 1 < ATTEMPTS.length) continue;
            throw new Error(lastProblem);
        }
        const reason = choice.finish_reason;
        if (reason === 'length') {
            lastProblem = `DeepSeek 输出达到长度上限（已生成 ${data.usage?.completion_tokens ?? '未知'} tokens）`;
        } else {
            // 部分中转/兼容接口不返回 finish_reason（或返回 null），只要 JSON 完整就接受
            try {
                const answer = JSON.parse(extractJson(readContent(choice)));
                if (Array.isArray(answer.answers) && answer.answers.length === questions.length) return answer.answers;
                lastProblem = 'DeepSeek 返回格式不完整';
            } catch {
                lastProblem = `DeepSeek 返回空内容或无法解析 JSON（finish_reason=${reason ?? '缺失'}）`;
            }
        }
        if (index + 1 < ATTEMPTS.length) console.warn(`${lastProblem}，正在重试`);
    }
    throw new Error(`${lastProblem}；重试后仍未获得完整答案，没有选择或提交题目`);
}
