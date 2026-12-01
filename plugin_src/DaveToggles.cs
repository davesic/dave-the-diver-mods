// Dave Toggles 1.4 — BepInEx 5 плагин для Dave the Diver.
//
// Настройки: BepInEx/config/dave_toggles.ini (пишет Python UI, плагин перечитывает каждые 0.5 с)
// Команды:   BepInEx/config/dave_commands.txt (например add_gold=10000; выполняется и удаляется)
// Хоткеи в игре: F4 урон, F5 кислород, F6 вес, F7 патроны, F8 ускорение,
//                F9 к цели квеста, F10 к фото-точке, F11 назад.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;

namespace DaveToggles
{
    [BepInPlugin(GUID, "Dave Toggles", "1.4.0")]
    public class Plugin : BaseUnityPlugin
    {
        public const string GUID = "local.dave.toggles";
        static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        internal static ManualLogSource Log;
        internal static bool InfiniteOxygen, NoWeight, InfiniteAmmo, SpeedEnabled;
        internal static float SpeedValue = 1.5f;
        internal static float SpeedMultiplier => SpeedEnabled ? SpeedValue : 1f;
        internal static bool DamageEnabled;
        internal static float DamageValue = 2f;
        internal static float DamageMultiplier => DamageEnabled ? DamageValue : 1f;

        static string _iniPath, _cmdPath;
        static DateTime _iniStamp = DateTime.MinValue;
        static float _nextCheck;
        static bool _weightDirty;
        static int _lastHotkeyFrame = -1;

        // всплывающее сообщение в углу экрана
        static string _toast;
        static float _toastUntil;
        GUIStyle _toastStyle;

        void Awake()
        {
            Log = Logger;
            _iniPath = Path.Combine(Paths.ConfigPath, "dave_toggles.ini");
            _cmdPath = Path.Combine(Paths.ConfigPath, "dave_commands.txt");
            if (!File.Exists(_iniPath)) SaveIni();
            ReloadIfChanged(force: true);

            var h = new Harmony(GUID);
            foreach (var t in new[] {
                typeof(Patch_BreathUpdate), typeof(Patch_BreathHandlerUpdate),
                typeof(Patch_CheckOverloaded), typeof(Patch_RefreshOverweight),
                typeof(Patch_DecreaseBullet), typeof(Patch_MoveSpeed), typeof(Patch_Damage) })
            {
                try { h.CreateClassProcessor(t).Patch(); }
                catch (Exception e) { Log.LogError("Не удалось применить " + t.Name + ": " + e.Message); }
            }
            Log.LogInfo("Dave Toggles загружен. Настройки: " + _iniPath);
        }

        void Update() { Tick(); }

        void OnGUI()
        {
            if (_toast == null || Time.realtimeSinceStartup > _toastUntil) return;
            try
            {
                if (_toastStyle == null)
                {
                    _toastStyle = new GUIStyle(GUI.skin.box) { fontSize = 22, alignment = TextAnchor.MiddleCenter };
                    _toastStyle.normal.textColor = Color.white;
                }
                GUI.Box(new Rect(Screen.width / 2f - 220, 40, 440, 50), _toast, _toastStyle);
            }
            catch { }
        }

        internal static void Toast(string msg)
        {
            _toast = msg;
            _toastUntil = Time.realtimeSinceStartup + 2.5f;
            Log.LogInfo(msg);
        }

        // Вызывается из Update плагина и из Update игрока (на случай, если объект плагина отключён).
        internal static void Tick()
        {
            if (Time.frameCount != _lastHotkeyFrame)
            {
                _lastHotkeyFrame = Time.frameCount;
                Hotkeys.Poll();
            }
            float now = Time.realtimeSinceStartup;
            if (now < _nextCheck) return;
            _nextCheck = now + 0.5f;
            ReloadIfChanged(force: false);
            Commands.Process(_cmdPath);
            if (_weightDirty) { _weightDirty = false; Weight.Refresh(); }
        }

        internal static void ToggleFromHotkey(string key)
        {
            switch (key)
            {
                case "infinite_oxygen": InfiniteOxygen = !InfiniteOxygen; Toast("Кислород: " + OnOff(InfiniteOxygen)); break;
                case "no_weight": NoWeight = !NoWeight; _weightDirty = true; Toast("Без веса: " + OnOff(NoWeight)); break;
                case "infinite_ammo": InfiniteAmmo = !InfiniteAmmo; Toast("Патроны: " + OnOff(InfiniteAmmo)); break;
                case "damage_enabled": DamageEnabled = !DamageEnabled; Toast("Урон x" + DamageValue.ToString("0.0", Inv) + ": " + OnOff(DamageEnabled)); break;
                case "speed_enabled": SpeedEnabled = !SpeedEnabled; Toast("Ускорение x" + SpeedValue.ToString("0.0", Inv) + ": " + OnOff(SpeedEnabled)); break;
            }
            SaveIni();
        }

        static string OnOff(bool v) => v ? "ВКЛ" : "выкл";

        static void SaveIni()
        {
            try
            {
                var text =
                    "infinite_oxygen=" + (InfiniteOxygen ? 1 : 0) + "\n" +
                    "no_weight=" + (NoWeight ? 1 : 0) + "\n" +
                    "infinite_ammo=" + (InfiniteAmmo ? 1 : 0) + "\n" +
                    "speed_enabled=" + (SpeedEnabled ? 1 : 0) + "\n" +
                    "speed=" + SpeedValue.ToString("0.00", Inv) + "\n" +
                    "damage_enabled=" + (DamageEnabled ? 1 : 0) + "\n" +
                    "damage=" + DamageValue.ToString("0.00", Inv) + "\n";
                File.WriteAllText(_iniPath, text);
                _iniStamp = File.GetLastWriteTimeUtc(_iniPath);
            }
            catch (Exception e) { Log.LogWarning("Не удалось сохранить настройки: " + e.Message); }
        }

        static void ReloadIfChanged(bool force)
        {
            try
            {
                if (!File.Exists(_iniPath)) return;
                var stamp = File.GetLastWriteTimeUtc(_iniPath);
                if (!force && stamp == _iniStamp) return;
                _iniStamp = stamp;
                var d = new Dictionary<string, string>();
                foreach (var raw in File.ReadAllLines(_iniPath))
                {
                    var line = raw.Trim();
                    int eq = line.IndexOf('=');
                    if (eq <= 0 || line.StartsWith("#") || line.StartsWith(";")) continue;
                    d[line.Substring(0, eq).Trim().ToLowerInvariant()] = line.Substring(eq + 1).Trim().ToLowerInvariant();
                }
                bool B(string k) => d.TryGetValue(k, out var v) && (v == "1" || v == "true" || v == "on" || v == "yes");

                bool oxy = B("infinite_oxygen"), w = B("no_weight"), ammo = B("infinite_ammo"), spd = B("speed_enabled");
                float sv = SpeedValue;
                if (d.TryGetValue("speed", out var s) && float.TryParse(s.Replace(',', '.'), NumberStyles.Float, Inv, out var f))
                    sv = Mathf.Clamp(f, 0.5f, 5f);

                bool dmg = B("damage_enabled");
                float dv = DamageValue;
                if (d.TryGetValue("damage", out var ds) && float.TryParse(ds.Replace(',', '.'), NumberStyles.Float, Inv, out var df))
                    dv = Mathf.Clamp(df, 1f, 10f);
                if (dmg != DamageEnabled || Math.Abs(dv - DamageValue) > 0.001f || force)
                    Log.LogInfo($"Множитель урона: {OnOff(dmg)} x{dv.ToString("0.00", Inv)}");
                DamageEnabled = dmg; DamageValue = dv;

                if (w != NoWeight) _weightDirty = true;
                if (force || oxy != InfiniteOxygen || w != NoWeight || ammo != InfiniteAmmo || spd != SpeedEnabled || Math.Abs(sv - SpeedValue) > 0.001f)
                    Log.LogInfo($"Настройки: кислород={OnOff(oxy)}, вес={OnOff(w)}, патроны={OnOff(ammo)}, ускорение={OnOff(spd)} x{sv.ToString("0.00", Inv)}");
                InfiniteOxygen = oxy; NoWeight = w; InfiniteAmmo = ammo; SpeedEnabled = spd; SpeedValue = sv;
            }
            catch (Exception e) { Log.LogWarning("Ошибка чтения настроек: " + e.Message); }
        }
    }

    // ---------- Горячие клавиши ----------

    static class Hotkeys
    {
        static readonly (KeyCode legacy, string newKey, string setting)[] Map =
        {
            (KeyCode.F4, "f4Key", "damage_enabled"),
            (KeyCode.F5, "f5Key", "infinite_oxygen"),
            (KeyCode.F6, "f6Key", "no_weight"),
            (KeyCode.F7, "f7Key", "infinite_ammo"),
            (KeyCode.F8, "f8Key", "speed_enabled"),
            (KeyCode.F9, "f9Key", "tp:quest"),
            (KeyCode.F10, "f10Key", "tp:photo"),
            (KeyCode.F11, "f11Key", "tp:back"),
        };
        static bool _legacyBroken, _newBroken;

        internal static void Poll()
        {
            foreach (var m in Map)
                if (Pressed(m.legacy, m.newKey))
                {
                    if (m.setting.StartsWith("tp:")) Teleport.Run(m.setting.Substring(3));
                    else Plugin.ToggleFromHotkey(m.setting);
                }
        }

        static bool Pressed(KeyCode legacy, string newKey)
        {
            // Новая Input System (игра использует её)
            if (!_newBroken)
            {
                try
                {
                    var kb = UnityEngine.InputSystem.Keyboard.current;
                    if (kb != null)
                    {
                        UnityEngine.InputSystem.Controls.KeyControl k = null;
                        switch (newKey)
                        {
                            case "f4Key": k = kb.f4Key; break;
                            case "f5Key": k = kb.f5Key; break;
                            case "f6Key": k = kb.f6Key; break;
                            case "f7Key": k = kb.f7Key; break;
                            case "f8Key": k = kb.f8Key; break;
                            case "f9Key": k = kb.f9Key; break;
                            case "f10Key": k = kb.f10Key; break;
                            case "f11Key": k = kb.f11Key; break;
                        }
                        return k != null && k.wasPressedThisFrame;
                    }
                }
                catch (Exception) { _newBroken = true; }
            }
            // Запасной вариант — старый Input
            if (!_legacyBroken)
            {
                try { return Input.GetKeyDown(legacy); }
                catch (Exception) { _legacyBroken = true; }
            }
            return false;
        }
    }

    // ---------- Команды (деньги) ----------

    static class Commands
    {
        internal static void Process(string path)
        {
            if (!File.Exists(path)) return;
            string[] lines;
            try { lines = File.ReadAllLines(path); } catch { return; }

            var remaining = new List<string>();
            foreach (var raw in lines)
            {
                var line = raw.Trim();
                int eq = line.IndexOf('=');
                if (eq <= 0) continue;
                var key = line.Substring(0, eq).Trim().ToLowerInvariant();
                var val = line.Substring(eq + 1).Trim();
                if (key == "add_gold" && long.TryParse(val, out var amount))
                {
                    // сейв ещё не загружен (главное меню) — оставляем, попробуем позже
                    if (!AddGold((int)Math.Max(int.MinValue, Math.Min(int.MaxValue, amount)))) remaining.Add(line);
                }
                else if (key == "teleport")
                {
                    Teleport.Run(val.ToLowerInvariant()); // выполняется один раз, даже если целей нет
                }
            }
            try
            {
                if (remaining.Count == 0) File.Delete(path);
                else if (remaining.Count != lines.Length) File.WriteAllLines(path, remaining.ToArray());
            }
            catch { }
        }

        static bool AddGold(int amount)
        {
            try
            {
                var commonDefine = AccessTools.TypeByName("CommonDefine");
                var goodsType = AccessTools.TypeByName("GoodsType");
                var singleton = AccessTools.TypeByName("SingletonNoMono`1").MakeGenericType(commonDefine);
                var inst = AccessTools.Property(singleton, "Instance").GetValue(null, null);
                var add = AccessTools.Method(commonDefine, "AddPlayerGoods");
                var gold = Enum.Parse(goodsType, "gold");
                add.Invoke(inst, new object[] { gold, amount, int.MaxValue, false });
                Plugin.Toast("Золото: +" + amount.ToString("N0", CultureInfo.InvariantCulture).Replace(',', ' '));
                return true;
            }
            catch (Exception e)
            {
                var inner = e is TargetInvocationException tie && tie.InnerException != null ? tie.InnerException : e;
                Plugin.Log.LogDebug("Деньги пока не добавить (сейв не загружен?): " + inner.Message);
                return false;
            }
        }
    }

    // ---------- Кислород ----------

    [HarmonyPatch]
    static class Patch_BreathUpdate
    {
        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("PlayerBreathHandler"), "BreathUpdate");
        static void Prefix(ref bool ___m_IsSetOxygen)
        {
            if (Plugin.InfiniteOxygen) ___m_IsSetOxygen = true;
        }
    }

    [HarmonyPatch]
    static class Patch_BreathHandlerUpdate
    {
        static MethodInfo _hpGetter, _maxHpGetter, _changeOxygen;
        static float _nextRefill;

        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("PlayerBreathHandler"), "Update");

        static void Postfix(object __instance, bool ___m_IsHPUpdate)
        {
            Plugin.Tick();
            if (!Plugin.InfiniteOxygen || !___m_IsHPUpdate) return;
            float now = Time.realtimeSinceStartup;
            if (now < _nextRefill) return;
            _nextRefill = now + 0.25f;
            try
            {
                var t = __instance.GetType();
                if (_hpGetter == null)
                {
                    _hpGetter = AccessTools.PropertyGetter(t, "HP");
                    _maxHpGetter = AccessTools.PropertyGetter(t, "MaxHP");
                    _changeOxygen = AccessTools.Method(t, "ChangeOxygenValue", new[] { typeof(float), typeof(float) });
                }
                float hp = (float)_hpGetter.Invoke(__instance, null);
                float max = (float)_maxHpGetter.Invoke(__instance, null);
                if (hp > 0f && max > 0f && hp < max - 0.5f)
                    _changeOxygen.Invoke(__instance, new object[] { hp, max - hp });
            }
            catch (Exception e)
            {
                Plugin.Log.LogWarning("Пополнение кислорода: " + e.Message);
                _nextRefill = now + 10f;
            }
        }
    }

    // ---------- Вес ----------

    static class Weight
    {
        internal static void Refresh()
        {
            try
            {
                var lootBoxType = AccessTools.TypeByName("LootBox");
                var singleton = AccessTools.TypeByName("SingletonNoMono`1");
                if (lootBoxType == null || singleton == null) return;
                var inst = AccessTools.Property(singleton.MakeGenericType(lootBoxType), "Instance")?.GetValue(null, null);
                if (inst == null) return;
                AccessTools.Method(lootBoxType, "RefreshOverweight", Type.EmptyTypes)?.Invoke(inst, null);
            }
            catch (Exception) { }
        }
    }

    [HarmonyPatch]
    static class Patch_CheckOverloaded
    {
        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("LootBox"), "CheckOverloadedState");
        static void Postfix(ref bool __result)
        {
            if (Plugin.NoWeight) __result = false;
        }
    }

    [HarmonyPatch]
    static class Patch_RefreshOverweight
    {
        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("LootBox"), "RefreshOverweight", new[] { typeof(float) });
        static void Prefix(ref float targetWeight)
        {
            if (Plugin.NoWeight) targetWeight = 0f;
        }
    }

    // ---------- Патроны ----------

    [HarmonyPatch]
    static class Patch_DecreaseBullet
    {
        static MethodInfo _isPlayer, _maxAmmo, _updateAmmo;

        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("GunWeaponHandler"), "DecreaseBullet");

        static bool Prefix(object __instance)
        {
            if (!Plugin.InfiniteAmmo) return true;
            try
            {
                var t = __instance.GetType();
                if (_isPlayer == null)
                {
                    _isPlayer = AccessTools.PropertyGetter(t, "IsPlayersHandler");
                    _maxAmmo = AccessTools.PropertyGetter(t, "m_MaxAmmo");
                    _updateAmmo = AccessTools.Method(t, "UpdateAmmo", new[] { typeof(int) });
                }
                if (!(bool)_isPlayer.Invoke(__instance, null)) return true;
                int max = (int)_maxAmmo.Invoke(__instance, null);
                if (max > 0) _updateAmmo.Invoke(__instance, new object[] { max });
                return false;
            }
            catch (Exception e)
            {
                Plugin.Log.LogWarning("Бесконечные патроны: " + e.Message);
                return true;
            }
        }
    }

    // ---------- Скорость ----------

    // Итоговая скорость плавания Дэйва умножается на множитель (кроме заскриптованных сцен).
    [HarmonyPatch]
    static class Patch_MoveSpeed
    {
        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("PlayerCharacter"), "DetermineMoveSpeed");
        static void Postfix(ref float __result, bool ___isForceMoveSpeedOn)
        {
            if (!___isForceMoveSpeedOn) __result *= Plugin.SpeedMultiplier;
        }
    }

    // ---------- Телепорт ----------

    static class Teleport
    {
        static readonly HashSet<string> VisitedQuest = new HashSet<string>();
        static readonly HashSet<string> VisitedPhoto = new HashSet<string>();
        static string _questSignature = "", _photoSignature = "";
        static float _lastQuestTime, _lastPhotoTime;
        static Vector2? _backPos;
        static readonly Dictionary<string, FieldInfo> FieldCache = new Dictionary<string, FieldInfo>();

        struct Target { public Vector2 pos; public string name; }

        internal static void Run(string what)
        {
            try
            {
                var player = GetPlayer();
                if (player == null) { Plugin.Toast("Телепорт работает только в погружении"); return; }
                switch (what)
                {
                    case "quest": GoNext(player, CollectQuestTargets(), VisitedQuest, ref _questSignature, ref _lastQuestTime, "Цель квеста", "Целей квеста в этой локации нет"); break;
                    case "photo": GoNext(player, CollectPhotoZones(), VisitedPhoto, ref _photoSignature, ref _lastPhotoTime, "Фото-точка", "Фото-точек в этой локации нет"); break;
                    case "back":
                        if (_backPos == null) { Plugin.Toast("Некуда возвращаться"); return; }
                        var cur = (Vector2)((Component)player).transform.position;
                        MovePlayer(player, _backPos.Value);
                        _backPos = cur;
                        Plugin.Toast("Вернулся назад");
                        break;
                }
            }
            catch (Exception e)
            {
                Plugin.Log.LogError("Телепорт: " + e);
                Plugin.Toast("Телепорт не удался (см. лог)");
            }
        }

        static object GetPlayer()
        {
            var igm = AccessTools.TypeByName("InGameManager");
            var p = AccessTools.Property(igm, "TryGetPlayerCharacter")?.GetValue(null, null);
            if (p == null || (p is UnityEngine.Object uo && uo == null)) return null;
            return p;
        }

        static void GoNext(object player, List<Target> targets, HashSet<string> visited, ref string signature, ref float lastTime, string label, string emptyMsg)
        {
            if (targets.Count == 0) { Plugin.Toast(emptyMsg); return; }

            // Новый набор целей или давно не нажимали — начинаем обход заново.
            var sig = string.Join("|", targets.ConvertAll(t => Key(t.pos)).ToArray());
            if (sig != signature || Time.realtimeSinceStartup - lastTime > 90f) { visited.Clear(); signature = sig; }
            lastTime = Time.realtimeSinceStartup;

            var here = (Vector2)((Component)player).transform.position;
            targets.Sort((a, b) => Vector2.Distance(here, a.pos).CompareTo(Vector2.Distance(here, b.pos)));
            var candidates = targets.FindAll(t => !visited.Contains(Key(t.pos)) && Vector2.Distance(here, t.pos) > 4f);
            if (candidates.Count == 0)
            {
                visited.Clear();
                candidates = targets.FindAll(t => Vector2.Distance(here, t.pos) > 4f);
                if (candidates.Count == 0) { Plugin.Toast(label + ": вы уже на месте"); return; }
            }
            var target = candidates[0];
            visited.Add(Key(target.pos));
            int index = targets.FindIndex(t => Key(t.pos) == Key(target.pos)) + 1;
            float dist = Vector2.Distance(here, target.pos);

            _backPos = here;
            MovePlayer(player, FindFreeSpot(player, target.pos));
            Plugin.Toast($"{label} {visited.Count}/{targets.Count} · {dist:0} м");
            Plugin.Log.LogInfo($"Телепорт: {label} '{target.name}' {target.pos} (ближайшая №{index})");
        }

        static string Key(Vector2 p) => Mathf.RoundToInt(p.x) + "," + Mathf.RoundToInt(p.y);

        // ----- поиск целей квеста: ровно те объекты, которые игра сейчас считает активными
        static List<Target> CollectQuestTargets()
        {
            var list = new List<Target>();
            AddActive(list, "MissionTargetIndicator", o => Get<bool>(o, "MissionTargetIndicator", "enabled", isProp: true) && Get<object>(o, "MissionTargetIndicator", "_task") != null);
            AddActive(list, "MissionTargetRadar", o => Get<bool>(o, "MissionTargetRadar", "onCondition"));
            AddActive(list, "MissionTargetDestination", o => Get<bool>(o, "MissionTargetDestination", "enabled", isProp: true) && Get<object>(o, "MissionTargetDestination", "onTask") != null);
            AddActive(list, "MissionTargetInvestigate", o => Get<object>(o, "MissionTargetInvestigate", "onTask") != null && !Get<bool>(o, "MissionTargetInvestigate", "done"));
            return Dedupe(list);
        }

        static List<Target> CollectPhotoZones()
        {
            var list = new List<Target>();
            AddActive(list, "PhotoZone", o => true);
            AddActive(list, "InteractionGimmick_PhotoZone", o => true);
            return Dedupe(list);
        }

        static void AddActive(List<Target> list, string typeName, Func<object, bool> isActive)
        {
            var t = AccessTools.TypeByName(typeName);
            if (t == null) return;
            UnityEngine.Object[] objs;
            try { objs = UnityEngine.Object.FindObjectsByType(t, FindObjectsSortMode.None); }
            catch { objs = UnityEngine.Object.FindObjectsOfType(t); }
            var camZ = Camera.main != null ? Camera.main.transform.position.z : float.NegativeInfinity;
            foreach (var o in objs)
            {
                try
                {
                    var c = o as Component;
                    if (c == null || !c.gameObject.activeInHierarchy) continue;
                    if (!isActive(o)) continue;
                    var p = c.transform.position;
                    if (p.z < camZ) continue; // за камерой — другой слой сцены, как и игра, пропускаем
                    list.Add(new Target { pos = p, name = c.gameObject.name });
                }
                catch { }
            }
        }

        static List<Target> Dedupe(List<Target> list)
        {
            var res = new List<Target>();
            foreach (var t in list)
                if (!res.Exists(r => Vector2.Distance(r.pos, t.pos) < 2f)) res.Add(t);
            return res;
        }

        static T Get<T>(object o, string typeName, string member, bool isProp = false)
        {
            if (isProp)
            {
                if (member == "enabled") return (T)(object)((Behaviour)o).enabled;
                return (T)AccessTools.Property(o.GetType(), member).GetValue(o, null);
            }
            var key = typeName + "." + member;
            if (!FieldCache.TryGetValue(key, out var f))
            {
                f = AccessTools.Field(AccessTools.TypeByName(typeName), member);
                FieldCache[key] = f;
            }
            if (f == null) return default(T);
            var v = f.GetValue(o);
            return v == null ? default(T) : (T)v;
        }

        // ----- перемещение
        static Vector2 FindFreeSpot(object player, Vector2 target)
        {
            var playerCols = ((Component)player).GetComponentsInChildren<Collider2D>();
            Vector2[] offsets =
            {
                new Vector2(0, 0), new Vector2(0, 1.5f), new Vector2(1.5f, 0), new Vector2(-1.5f, 0), new Vector2(0, -1.5f),
                new Vector2(0, 3f), new Vector2(2.5f, 1.5f), new Vector2(-2.5f, 1.5f), new Vector2(3f, 0), new Vector2(-3f, 0),
                new Vector2(0, -3f), new Vector2(0, 4.5f),
            };
            foreach (var off in offsets)
            {
                var p = target + off;
                bool blocked = false;
                foreach (var col in Physics2D.OverlapCircleAll(p, 0.6f))
                {
                    if (col == null || col.isTrigger) continue;
                    if (Array.IndexOf(playerCols, col) >= 0) continue;
                    if (col.attachedRigidbody != null && col.attachedRigidbody.bodyType == RigidbodyType2D.Dynamic) continue; // рыба и т.п.
                    blocked = true; break;
                }
                if (!blocked) return p;
            }
            return target;
        }

        static void MovePlayer(object player, Vector2 pos)
        {
            var pt = player.GetType();
            var setPos = AccessTools.Method(pt, "SetPosition", new[] { typeof(Vector2) });
            if (setPos != null) setPos.Invoke(player, new object[] { pos });
            else ((Component)player).transform.position = new Vector3(pos.x, pos.y, ((Component)player).transform.position.z);

            // гасим инерцию, чтобы не вылететь дальше
            var rb = ((Component)player).GetComponent<Rigidbody2D>();
            if (rb != null) { rb.position = pos; rb.linearVelocity = Vector2.zero; }

            // камера: пересчитать границы под новое место
            try
            {
                var igmT = AccessTools.TypeByName("InGameManager");
                var singleton = AccessTools.TypeByName("Singleton`1").MakeGenericType(igmT);
                var igm = AccessTools.Property(singleton, "Instance").GetValue(null, null);
                AccessTools.Method(igmT, "RefreshCameraBound")?.Invoke(igm, null);
            }
            catch { }
        }
    }

    // ---------- Урон ----------

    // Урон, который наносит Дэйв (гарпун, ружьё, нож и т.д.), умножается. Урон по самому Дэйву не трогаем.
    [HarmonyPatch(typeof(Damageable), nameof(Damageable.TakeDamage))]
    static class Patch_Damage
    {
        static void Prefix(Damageable __instance, ref AttackData data)
        {
            float mult = Plugin.DamageMultiplier;
            if (mult == 1f || data.damage <= 0 || data.attacker == null) return;
            try
            {
                var player = InGameManager.TryGetPlayerCharacter;
                if (player == null) return;
                var playerRoot = player.transform.root;
                if (__instance.transform.root == playerRoot) return; // это сам Дэйв

                Transform owner = null;
                try { owner = data.attacker.GetOwnerTransform(); } catch { }
                if (owner == null && data.attacker is Component c) owner = c.transform;
                if (owner == null || owner.root != playerRoot) return; // бьёт не Дэйв

                data.damage = Math.Max(1, Mathf.RoundToInt(data.damage * mult));
            }
            catch { }
        }
    }
}
