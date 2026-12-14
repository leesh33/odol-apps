-- ─────────────────────────────────────────────────────────────
-- 오돌 앱스(odol-apps) 소개 페이지 · 누적/일별 방문 + 앱별 클릭 수 + 관리페이지
-- 프로젝트: zdcdvjlssncsawpqsjwe (릴스핀·인생 한 턴과 같은 Supabase)
-- ─────────────────────────────────────────────────────────────
-- Supabase 대시보드 → SQL Editor 에 이 파일을 통째로 붙여 넣고 Run 하면 됩니다.
-- (다시 실행해도 안전합니다 — `create table if not exists` · `create or replace`
--  · 기존 odol_apps_visitors / odol_apps_clicks 의 누적 데이터는 건드리지 않습니다.)
--
--  · public.odol_apps_visitors — 기기마다 만든 **임의의 visitor_id**(UUID 모양) 한 줄.
--      이메일·이름·IP·기기 정보·위치는 저장하지 않습니다. views 는 그 기기가 연 횟수.
--  · public.odol_apps_clicks — 앱별 클릭 누적 한 줄(app_id 당 1행).
--  · public.odol_apps_daily_visitors — (한국 날짜, visitor_id) 한 줄 = 그날 그 기기가 방문함.
--  · public.odol_apps_daily_stats — 한국 날짜별 방문자 수·조회수 집계(하루 1행).
--  · odol_apps_visit(p_visitor_id) — 방문 1회 기록하고
--      { visitors, views, today_visitors, today_views, mine } 을 돌려줍니다.
--  · odol_apps_click(p_app_id) — 그 앱 클릭 +1 후 { clicks } 를 돌려줍니다.
--  · odol_apps_stats() — 지금 숫자(누적 방문자·조회·오늘 방문자·조회·앱별 클릭)를 읽습니다.
--  · odol_apps_admin_config — 관리페이지 비밀번호(bcrypt 해시) 한 줄. 아래 6번 설명 참고.
--  · odol_apps_admin_data(p_pin, p_days) — 관리페이지용 요약·일별 추이·앱별 순위.
--      비밀번호가 틀리면 `unauthorized` 오류(28000)를 냅니다.
--  · odol_apps_daily_trend(p_pin, p_days) — 위 함수의 일별 추이 배열만 돌려줍니다.
--
--  · 권한
--      테이블: RLS 를 켜고 정책을 두지 않습니다 → 직접 select/insert 불가, RPC 로만.
--      함수: anon·authenticated 실행 가능(익명 방문자를 세야 하므로).
--      기존 앱 테이블(app_visits 등)은 건드리지 않습니다 — odol_apps_* 만 씁니다.
--  · 클릭 수는 앱 id 로 나뉩니다:
--      'footballcoach' | 'life-turn' | 'samguk-han-turn' | 'reelpin' | 'theko' | 'ggoripin' | 'sokboine'
--  · 날짜 경계는 모두 한국 시간(Asia/Seoul) 자정입니다.
--      (now() at time zone 'Asia/Seoul')::date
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
    'footballcoach', 'life-turn', 'samguk-han-turn', 'reelpin', 'theko', 'ggoripin', 'sokboine'
  )),
  constraint odol_apps_clicks_count_check check (clicks >= 0)
);

-- 새 앱(풋볼코치)을 더할 때는 이미 만들어진 표의 CHECK 도 함께 바꿔야 한다.
alter table public.odol_apps_clicks drop constraint if exists odol_apps_clicks_app_check;
alter table public.odol_apps_clicks add constraint odol_apps_clicks_app_check check (app_id in (
  'footballcoach', 'life-turn', 'samguk-han-turn', 'reelpin', 'theko', 'ggoripin', 'sokboine'
));

-- 일별(한국 날짜) — 그날 방문한 기기 목록, 그날의 집계.
create table if not exists public.odol_apps_daily_visitors (
  day        date not null,                                 -- 한국 시간 기준 날짜
  visitor_id text not null,
  first_seen timestamptz not null default now(),
  primary key (day, visitor_id),
  constraint odol_apps_daily_visitors_id_check check (visitor_id ~ '^[A-Za-z0-9_-]{8,64}$')
);

create table if not exists public.odol_apps_daily_stats (
  day      date   primary key,                              -- 한국 시간 기준 날짜
  visitors bigint not null default 0,
  views    bigint not null default 0,
  constraint odol_apps_daily_stats_count_check check (visitors >= 0 and views >= 0)
);

comment on table  public.odol_apps_visitors        is '오돌 앱스 소개 페이지 방문 — visitor_id 는 기기가 만든 임의 UUID(이메일·IP 없음)';
comment on table  public.odol_apps_clicks          is '오돌 앱스 소개 페이지 앱별 링크 클릭 누적';
comment on table  public.odol_apps_daily_visitors  is '오돌 앱스 한국 날짜별 방문 기기(그날 유니크 방문자)';
comment on table  public.odol_apps_daily_stats     is '오돌 앱스 한국 날짜별 방문자·조회수 집계';
comment on column public.odol_apps_visitors.views  is '그 기기가 소개 페이지를 연 횟수';

-- 직접 읽고 쓰지 못하게 한다 — 아래 RPC 로만.
alter table public.odol_apps_visitors       enable row level security;
alter table public.odol_apps_clicks         enable row level security;
alter table public.odol_apps_daily_visitors enable row level security;
alter table public.odol_apps_daily_stats    enable row level security;
revoke all on table public.odol_apps_visitors       from public, anon, authenticated;
revoke all on table public.odol_apps_clicks         from public, anon, authenticated;
revoke all on table public.odol_apps_daily_visitors from public, anon, authenticated;
revoke all on table public.odol_apps_daily_stats    from public, anon, authenticated;

-- 2. 오늘 날짜 백필 — 이미 있던 누적 방문자 중 last_seen 이 오늘인 기기를 오늘 방문으로 옮긴다.
--    (처음 한 번만 의미가 있고, 여러 번 실행해도 숫자가 부풀지 않는다.)
with today as (select (now() at time zone 'Asia/Seoul')::date as d)
insert into public.odol_apps_daily_visitors (day, visitor_id)
select t.d, v.visitor_id
from public.odol_apps_visitors v, today t
where (v.last_seen at time zone 'Asia/Seoul')::date = t.d
on conflict (day, visitor_id) do nothing;

with today as (select (now() at time zone 'Asia/Seoul')::date as d),
     counted as (
       select dv.day, count(*)::bigint as visitors
       from public.odol_apps_daily_visitors dv, today t
       where dv.day = t.d
       group by dv.day
     )
insert into public.odol_apps_daily_stats as s (day, visitors, views)
select c.day, c.visitors, 0 from counted c
on conflict (day) do update
  set visitors = greatest(s.visitors, excluded.visitors);

-- 3. 방문 1회 기록 — 누구나 ──────────────────────────────────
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
  v_day      date    := (now() at time zone 'Asia/Seoul')::date;
  v_new      integer := null;
  v_today_v  bigint  := 0;
  v_today_w  bigint  := 0;
begin
  if v_id !~ '^[A-Za-z0-9_-]{8,64}$' then
    raise exception 'invalid visitor_id' using errcode = '22023';
  end if;

  insert into public.odol_apps_visitors as v (visitor_id, views, first_seen, last_seen)
  values (v_id, 1, now(), now())
  on conflict (visitor_id)
  do update set views = v.views + 1, last_seen = now()
  returning v.views into v_mine;

  -- 그날 처음 오는 기기면 1, 이미 왔던 기기면 0
  insert into public.odol_apps_daily_visitors (day, visitor_id)
  values (v_day, v_id)
  on conflict (day, visitor_id) do nothing
  returning 1 into v_new;

  insert into public.odol_apps_daily_stats as s (day, visitors, views)
  values (v_day, coalesce(v_new, 0), 1)
  on conflict (day)
  do update set visitors = s.visitors + coalesce(v_new, 0),
                views    = s.views + 1
  returning s.visitors, s.views into v_today_v, v_today_w;

  select count(*), coalesce(sum(views), 0) into v_visitors, v_views
  from public.odol_apps_visitors;

  return jsonb_build_object(
    'ok', true,
    'visitors', v_visitors,
    'views', v_views,
    'today_visitors', v_today_v,
    'today_views', v_today_w,
    'mine', v_mine
  );
end;
$$;

comment on function public.odol_apps_visit(text) is '오돌 앱스 방문 1회 기록 — 누적·오늘(한국 날짜) 방문자/조회수를 함께 갱신해 반환';

-- 4. 앱 링크 클릭 +1 — 누구나 ────────────────────────────────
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
  if v_app not in ('footballcoach', 'life-turn', 'samguk-han-turn', 'reelpin', 'theko', 'ggoripin', 'sokboine') then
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

-- 5. 지금 숫자 읽기 — 누구나(푸터용) ──────────────────────────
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
    'today_visitors', coalesce((
      select visitors from public.odol_apps_daily_stats
      where day = (now() at time zone 'Asia/Seoul')::date), 0),
    'today_views', coalesce((
      select views from public.odol_apps_daily_stats
      where day = (now() at time zone 'Asia/Seoul')::date), 0),
    'clicks',   coalesce((select jsonb_object_agg(app_id, clicks) from public.odol_apps_clicks), '{}'::jsonb)
  );
$$;

comment on function public.odol_apps_stats() is '오돌 앱스 누적·오늘 방문자/조회수, 앱별 클릭 수';

-- 6. 관리페이지 잠금 설정 ─────────────────────────────────────
--   비밀번호는 **이 저장소에 적지 않습니다.** 표에는 bcrypt 해시만 들어갑니다.
--   표를 만든 뒤 Supabase SQL Editor 에서 아래를 한 번 실행해 해시를 넣으세요.
--   (직접 넣은 값은 SQL Editor 기록에만 남고 GitHub 에는 올라가지 않습니다.)
--
--     insert into public.odol_apps_admin_config (id, pin_hash)
--     values (1, extensions.crypt('<비밀번호>', extensions.gen_salt('bf', 12)))
--     on conflict (id) do update
--       set pin_hash = excluded.pin_hash, updated_at = now();
--
--   비밀번호를 바꿀 때도 위 한 줄만 다시 실행하면 됩니다.
create table if not exists public.odol_apps_admin_config (
  id         integer     primary key,
  pin_hash   text        not null,                          -- bcrypt 해시 (평문 저장 금지)
  updated_at timestamptz not null default now(),
  constraint odol_apps_admin_config_single_row check (id = 1)
);

comment on table public.odol_apps_admin_config is '오돌 앱스 관리페이지 잠금 — bcrypt 해시 한 줄(평문 비밀번호 없음)';

alter table public.odol_apps_admin_config enable row level security;
revoke all on table public.odol_apps_admin_config from public, anon, authenticated;

-- 7. 관리페이지 데이터 — 비밀번호가 맞을 때만 ────────────────
create or replace function public.odol_apps_admin_data(p_pin text, p_days integer default 30)
returns jsonb
language plpgsql
security definer
set search_path = public, extensions, pg_temp
as $$
declare
  v_days  integer := least(greatest(coalesce(p_days, 30), 1), 365);
  v_ok    boolean := false;
  v_today date    := (now() at time zone 'Asia/Seoul')::date;
  v_trend jsonb;
  v_apps  jsonb;
  v_sum   jsonb;
begin
  select exists (
    select 1
    from public.odol_apps_admin_config c
    where c.id = 1
      and c.pin_hash <> ''
      and extensions.crypt(coalesce(p_pin, ''), c.pin_hash) = c.pin_hash
  ) into v_ok;

  if not v_ok then
    perform pg_sleep(0.4);                                  -- 짧은 지연으로 연속 시도를 늦춘다
    raise exception 'unauthorized' using errcode = '28000';
  end if;

  select coalesce(jsonb_agg(to_jsonb(t) order by t.day), '[]'::jsonb) into v_trend
  from (
    select d::date                    as day,
           coalesce(s.visitors, 0)    as visitors,
           coalesce(s.views, 0)       as views
    from generate_series(v_today - (v_days - 1), v_today, interval '1 day') as d
    left join public.odol_apps_daily_stats s on s.day = d::date
  ) t;

  select coalesce(jsonb_agg(to_jsonb(a) order by a.clicks desc, a.app_id), '[]'::jsonb) into v_apps
  from (
    select x.app_id, coalesce(c.clicks, 0)::bigint as clicks
    from (values ('footballcoach'), ('life-turn'), ('samguk-han-turn'), ('reelpin'),
                 ('theko'), ('ggoripin'), ('sokboine')) as x(app_id)
    left join public.odol_apps_clicks c on c.app_id = x.app_id
  ) a;

  select jsonb_build_object(
    'today_visitors', coalesce((select visitors from public.odol_apps_daily_stats where day = v_today), 0),
    'today_views',    coalesce((select views    from public.odol_apps_daily_stats where day = v_today), 0),
    'visitors',       (select count(*) from public.odol_apps_visitors),
    'views',          coalesce((select sum(views) from public.odol_apps_visitors), 0),
    'clicks',         coalesce((select sum(clicks) from public.odol_apps_clicks), 0),
    'first_seen',     (select min(first_seen) from public.odol_apps_visitors)
  ) into v_sum;

  return jsonb_build_object(
    'ok', true,
    'today', v_today,
    'days', v_days,
    'server_time', now(),
    'summary', v_sum,
    'trend', v_trend,
    'apps', v_apps
  );
end;
$$;

comment on function public.odol_apps_admin_data(text, integer) is '오돌 앱스 관리페이지 요약·일별 추이·앱별 클릭(비밀번호 확인 후)';

create or replace function public.odol_apps_daily_trend(p_pin text, p_days integer default 30)
returns jsonb
language sql
security definer
set search_path = public, extensions, pg_temp
as $$
  select (public.odol_apps_admin_data(p_pin, p_days)) -> 'trend';
$$;

comment on function public.odol_apps_daily_trend(text, integer) is '오돌 앱스 최근 N일 일별 방문자·조회수(비밀번호 확인 후)';

-- 8. 실행 권한 ──────────────────────────────────────────────
revoke all on function public.odol_apps_visit(text) from public;
revoke all on function public.odol_apps_click(text) from public;
revoke all on function public.odol_apps_stats() from public;
revoke all on function public.odol_apps_admin_data(text, integer) from public;
revoke all on function public.odol_apps_daily_trend(text, integer) from public;
grant execute on function public.odol_apps_visit(text) to anon, authenticated;
grant execute on function public.odol_apps_click(text) to anon, authenticated;
grant execute on function public.odol_apps_stats() to anon, authenticated;
grant execute on function public.odol_apps_admin_data(text, integer) to anon, authenticated;
grant execute on function public.odol_apps_daily_trend(text, integer) to anon, authenticated;
