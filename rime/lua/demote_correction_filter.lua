-- 纠错/模糊候选温和退让滤镜（必须放在 lua_filter@*corrector 之前）
-- 目的：
--   1. 当用户输入了合法全拼/简拼且存在精确词条匹配时，将邻键纠错、字母打反与模糊音候选
--      排到前 exact_ahead 个精确匹配之后，避免生词首次查找时被高频词的邻键纠错挤走。
--   2. 当用户确实打错（没有同跨度的精确词条匹配）时，纠错候选直接留在第 1 位，保留容错。
--   3. 绝不把低排位的整句（sentence）反超到高排位纠错词条之前，也保留原本排在第 1 位的整句。

local M = {}

local function normalize_py(s)
    s = s:lower():gsub("[%s']", "")
    s = s:gsub("([nl])ue", "%1ve")
    s = s:gsub("([jqxy])v", "%1u")
    return s
end

-- 判断 typed 是否按顺序精确匹配 syls（支持全拼、首字母简拼、zh/ch/sh 声母简拼）
local function matches_syllables(typed, syls)
    local n_syl = #syls
    local n_typed = #typed
    if n_syl == 0 or n_typed == 0 then
        return true
    end

    if typed == table.concat(syls, "") then
        return true
    end

    local memo = {}
    local function dfs(pos, idx)
        if idx > n_syl then
            return pos > n_typed
        end
        if pos > n_typed then
            return false
        end
        local key = pos * 32 + idx
        local cached = memo[key]
        if cached ~= nil then
            return cached
        end

        local s = syls[idx]
        local ok = false

        local slen = #s
        if pos + slen - 1 <= n_typed and typed:sub(pos, pos + slen - 1) == s then
            if dfs(pos + slen, idx + 1) then
                ok = true
            end
        end

        if not ok and slen >= 2 then
            local init2 = s:sub(1, 2)
            if (init2 == "zh" or init2 == "ch" or init2 == "sh")
                and pos + 1 <= n_typed
                and typed:sub(pos, pos + 1) == init2
            then
                if dfs(pos + 2, idx + 1) then
                    ok = true
                end
            end
        end

        if not ok and typed:sub(pos, pos) == s:sub(1, 1) then
            if dfs(pos + 1, idx + 1) then
                ok = true
            end
        end

        memo[key] = ok
        return ok
    end

    return dfs(1, 1)
end

local function is_exact_phrase(cand, raw_input, delimiter)
    local ctype = cand.type or ""
    if ctype == "completion" or ctype == "punct" or ctype == "table" then
        return true
    end

    local comment = cand.comment or ""
    local pinyin = comment:match("^［(.-)］$")
    if not pinyin or #pinyin == 0 then
        return true
    end

    local span_raw = raw_input:sub(cand.start + 1, cand._end)
    if not span_raw or #span_raw == 0 then
        return true
    end

    local typed = normalize_py(span_raw)
    if #typed == 0 then
        return true
    end

    local py_clean = pinyin
    if delimiter and #delimiter > 0 then
        py_clean = py_clean:gsub(delimiter, " ")
    end

    local syls = {}
    for tok in py_clean:gmatch("%S+") do
        table.insert(syls, normalize_py(tok))
    end
    if #syls == 0 then
        return true
    end

    return matches_syllables(typed, syls)
end

function M.init(env)
    local config = env.engine.schema.config
    env.name_space = env.name_space:gsub("^*", "")
    local delimiter = config:get_string("speller/delimiter")
    if delimiter and #delimiter > 0 and delimiter:sub(1, 1) ~= " " then
        env.delimiter = delimiter:sub(1, 1)
    else
        env.delimiter = nil
    end
    env.exact_ahead = config:get_int(env.name_space .. "/exact_ahead") or 6
    env.scan_window = config:get_int(env.name_space .. "/scan_window") or 36
end

function M.func(input, env)
    local raw_input = env.engine.context.input or ""
    if #raw_input == 0 then
        for cand in input:iter() do
            yield(cand)
        end
        return
    end

    local exact_list = {}
    local demoted_list = {}
    local rest_list = {}
    local lead_end = nil
    local scanned = 0
    local limit = env.scan_window or 36
    local exact_ahead = env.exact_ahead or 6

    for cand in input:iter() do
        if lead_end == nil then
            lead_end = cand._end
        end

        if scanned < limit and cand._end == lead_end then
            scanned = scanned + 1
            local ctype = cand.type or ""
            if ctype == "sentence" then
                -- 原本就排在纠错词之前的整句保留原位；排在纠错词之后的整句不反超
                if #demoted_list == 0 then
                    table.insert(exact_list, cand)
                else
                    table.insert(demoted_list, cand)
                end
            elseif is_exact_phrase(cand, raw_input, env.delimiter) then
                table.insert(exact_list, cand)
            else
                table.insert(demoted_list, cand)
            end
        else
            table.insert(rest_list, cand)
            break
        end
    end

    if #exact_list == 0 then
        for _, c in ipairs(demoted_list) do
            yield(c)
        end
    else
        local head_n = math.min(#exact_list, exact_ahead)
        for i = 1, head_n do
            yield(exact_list[i])
        end
        for _, c in ipairs(demoted_list) do
            yield(c)
        end
        for i = head_n + 1, #exact_list do
            yield(exact_list[i])
        end
    end

    for _, c in ipairs(rest_list) do
        yield(c)
    end
    for cand in input:iter() do
        yield(cand)
    end
end

return M
