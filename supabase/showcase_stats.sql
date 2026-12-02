-- ─────────────────────────────────────────────────────────────
-- 오돌 앱스(odol-apps) 소개 페이지 · 누적 방문 + 앱별 클릭 수
-- 프로젝트: zdcdvjlssncsawpqsjwe (릴스핀·인생 한 턴과 같은 Supabase)
-- ─────────────────────────────────────────────────────────────
-- Supabase 대시보드 → SQL Editor 에 이 파일을 통째로 붙여 넣고 Run 하면 됩니다.
-- (다시 실행해도 안전합니다 — `create table if not exists` · `create or replace`)
--
--  · public.odol_apps_visitors — 기기마다 만든 **임의의 visitor_id**(UUID 모양) 한 줄.
--      이메일·이름·IP·기기 정보·위치는 저장하지 않습니다. views 는 그 기기가 연 횟수.
--  · public.odol_apps_clicks — 앱별 클릭 누적 한 줄(app_id 당 1행).
--  · odol_apps_visit(p_visitor_id) — 방문 1회 기록하고 {visitors, views} 를 돌려줍니다.
--  · odol_apps_click(p_app_id) — 그 앱 클릭 +1 후 {clicks} 를 돌려줍니다.
--  · odol_apps_stats() — 지금 숫자(방문자·조회·앱별 클릭)를 읽습니다.
--
--  · 권한
--      테이블: RLS 를 켜고 정책을 두지 않습니다 → 직접 select/insert 불가, RPC 로만.
--      함수: anon·authenticated 실행 가능(익명 방문자를 세야 하므로).
--      기존 앱 테이블(app_visits 등)은 건드리지 않습니다 — odol_apps_* 만 씁니다.
--  · 클릭 수는 앱 id 로 나뉩니다:
--      'life-turn' | 'samguk-han-turn' | 'reelpin' | 'theko' | 'ggoripin' | 'sokboine'
-- ─────────────────────────────────────────────────────────────

-- 1. 테이블 ─────────────────────────────────────────────────
create table if not exists public.odol_apps_visitors (
  visitor_id text        primary key,                        -- 기기가 만든 임의 UUID (개인정보 없음)
  views      integer     not null default 1,                -- 그 기기가 페이지를 연 횟수
  first_seen timestamptz not null default now(),
  last_seen  timestamptz not null default now(),
  constraint odol_apps_visitors_id_check check (visitor_id ~ '^[A-Za-z0-9_-]{8,64}$'),
  constraint odol_apps_visitors_views_check check (views > 0)
);

create table if not exists public.odol_apps_clicks (
  app_id      text        primary key,
  clicks      bigint      not null default 0,
  first_click timestamptz not null default now(),
  last_click  timestamptz not null default now(),
  constraint odol_apps_clicks_app_check check (app_id in (
    'life-turn', 'samguk-han-turn', 'reelpin', 'theko', 'ggoripin', 'sokboine'
  )),
  constraint odol_apps_clicks_count_check check (clicks >= 0)
);

comment on table  public.odol_apps_visitors is '오돌 앱스 소개 페이지 방문 — visitor_id 는 기기가 만든 임의 UUID(이메일·IP 없음)';
comment on table  public.odol_apps_clicks   is '오돌 앱스 소개 페이지 앱별 링크 클릭 누적';
comment on column public.odol_apps_visitors.views is '그 기기가 소개 페이지를 연 횟수';

-- 직접 읽고 쓰지 못하게 한다 — 아래 RPC 로만.
alter table public.odol_apps_visitors enable row level security;
alter table public.odol_apps_clicks   enable row level security;
revoke all on table public.odol_apps_visitors from public;
revoke all on table public.odol_apps_visitors from anon;
revoke all on table public.odol_apps_visitors from authenticated;
revoke all on table public.odol_apps_clicks from public;
revoke all on table public.odol_apps_clicks from anon;
revoke all on table public.odol_apps_clicks from authenticated;

-- 2. 방문 1회 기록 — 누구나 ──────────────────────────────────
create or replace function public.odol_apps_visit(p_visitor_id text)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_id       text    := btrim(coalesce(p_visitor_id, ''));
  v_mine     integer := 0;
  v_visitors bigint  := 0;
  v_views    bigint  := 0;
begin
  if v_id !~ '^[A-Za-z0-9_-]{8,64}$' then
    raise exception 'invalid visitor_id' using errcode = '22023';
  end if;

  insert into public.odol_apps_visitors as v (visitor_id, views, first_seen, last_seen)
  values (v_id, 1, now(), now())
  on conflict (visitor_id)
  do update set views = v.views + 1, last_seen = now()
  returning v.views into v_mine;

  select count(*), coalesce(sum(views), 0) into v_visitors, v_views
  from public.odol_apps_visitors;

  return jsonb_build_object(
    'ok', true,
    'visitors', v_visitors,
    'views', v_views,
    'mine', v_mine
  );
end;
$$;

comment on function public.odol_apps_visit(text) is '오돌 앱스 방문 1회 기록 — 방문자(기기) 한 줄에 views +1 후 누적 방문자·조회수 반환';

-- 3. 앱 링크 클릭 +1 — 누구나 ────────────────────────────────
create or replace function public.odol_apps_click(p_app_id text)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_app    text   := lower(btrim(coalesce(p_app_id, '')));
  v_clicks bigint := 0;
begin
  if v_app not in ('life-turn', 'samguk-han-turn', 'reelpin', 'theko', 'ggoripin', 'sokboine') then
    raise exception 'unknown app_id' using errcode = '22023';
  end if;

  insert into public.odol_apps_clicks as c (app_id, clicks, first_click, last_click)
  values (v_app, 1, now(), now())
  on conflict (app_id)
  do update set clicks = c.clicks + 1, last_click = now()
  returning c.clicks into v_clicks;

  return jsonb_build_object('ok', true, 'app_id', v_app, 'clicks', v_clicks);
end;
$$;

comment on function public.odol_apps_click(text) is '오돌 앱스 앱별 링크 클릭 +1 후 누적 클릭 수 반환';

-- 4. 지금 숫자 읽기 — 누구나 ─────────────────────────────────
create or replace function public.odol_apps_stats()
returns jsonb
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select jsonb_build_object(
    'visitors', (select count(*) from public.odol_apps_visitors),
    'views',    coalesce((select sum(views) from public.odol_apps_visitors), 0),
    'clicks',   coalesce((select jsonb_object_agg(app_id, clicks) from public.odol_apps_clicks), '{}'::jsonb)
  );
$$;

comment on function public.odol_apps_stats() is '오돌 앱스 누적 방문자·조회수·앱별 클릭 수';

-- 5. 실행 권한 ──────────────────────────────────────────────
revoke all on function public.odol_apps_visit(text) from public;
revoke all on function public.odol_apps_click(text) from public;
revoke all on function public.odol_apps_stats() from public;
grant execute on function public.odol_apps_visit(text) to anon, authenticated;
grant execute on function public.odol_apps_click(text) to anon, authenticated;
grant execute on function public.odol_apps_stats() to anon, authenticated;
