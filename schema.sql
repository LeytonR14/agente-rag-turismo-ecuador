-- Ejecutar una vez en Supabase > SQL Editor
create extension if not exists vector;

create table if not exists conversaciones (
  thread_id uuid primary key,
  user_id   uuid not null references auth.users(id) on delete cascade,
  titulo    text not null default 'Nueva conversación',
  creado_en timestamptz not null default now()
);
create index if not exists idx_conv_user on conversaciones (user_id, creado_en desc);

-- Segunda capa de aislamiento (la app además filtra por user_id)
alter table conversaciones enable row level security;
create policy "solo_propias" on conversaciones
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
