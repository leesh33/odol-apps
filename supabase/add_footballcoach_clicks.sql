-- ─────────────────────────────────────────────────────────────
-- 풋볼코치 클릭 집계 추가 — 오돌 앱스(odol-apps), 프로젝트 zdcdvjlssncsawpqsjwe
-- Supabase 대시보드 → SQL Editor 에 붙여 넣고 Run. 여러 번 실행해도 안전합니다.
--  1) odol_apps_clicks 의 app_id CHECK 에 'footballcoach' 를 더한다
--  2) odol_apps_click(p_app_id) 이 'footballcoach' 를 받아들이게 바꾼다
--  3) 관리페이지 RPC odol_apps_admin_data 의 앱 목록에 'footballcoach' 를 더한다
--  4) 클릭 수가 0 이어도 카드에 0 이 보이도록 한 줄 넣어 둔다(선택·무해)
-- ─────────────────────────────────────────────────────────────

-- 1. CHECK 제약 교체
alter table public.odol_apps_clicks drop constraint if exists odol_apps_clicks_app_check;
alter table public.odol_apps_clicks add constraint odol_apps_clicks_app_check check (app_id in (
  'footballcoach', 'life-turn', 'samguk-han-turn', 'reelpin', 'theko', 'ggoripin', 'sokboine'
));

-- 2. 클릭 RPC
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

-- 3. 관리페이지 RPC (앱 목록에 footballcoach 추가)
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
    perform pg_sleep(0.4);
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

revoke all on function public.odol_apps_click(text) from public;
revoke all on function public.odol_apps_admin_data(text, integer) from public;
grant execute on function public.odol_apps_click(text) to anon, authenticated;
grant execute on function public.odol_apps_admin_data(text, integer) to anon, authenticated;
