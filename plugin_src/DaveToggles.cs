// Dave Toggles — простой BepInEx 5 плагин для Dave the Diver.
// Читает BepInEx/config/dave_toggles.ini (его пишет Python UI) и на лету
// включает/выключает: бесконечный кислород, отсутствие перегруза и бесконечные патроны.
using System;
using System.IO;
using System.Reflection;
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;

namespace DaveToggles
{
    [BepInPlugin(GUID, "Dave Toggles", "1.1.0")]
    public class Plugin : BaseUnityPlugin
    {
        public const string GUID = "local.dave.toggles";

        internal static ManualLogSource Log;
        internal static bool InfiniteOxygen;
        internal static bool NoWeight;
        internal static bool InfiniteAmmo;

        static string _iniPath;
        static DateTime _iniStamp = DateTime.MinValue;
        static float _nextCheck;
        static bool _weightDirty;

        void Awake()
        {
            Log = Logger;
            _iniPath = Path.Combine(Paths.ConfigPath, "dave_toggles.ini");
            if (!File.Exists(_iniPath))
                File.WriteAllText(_iniPath, "infinite_oxygen=0\nno_weight=0\ninfinite_ammo=0\n");
            ReloadIfChanged(force: true);

            var h = new Harmony(GUID);
            PatchSafe(h, typeof(Patch_BreathUpdate));
            PatchSafe(h, typeof(Patch_BreathHandlerUpdate));
            PatchSafe(h, typeof(Patch_CheckOverloaded));
            PatchSafe(h, typeof(Patch_RefreshOverweight));
            PatchSafe(h, typeof(Patch_DecreaseBullet));
            Log.LogInfo("Dave Toggles загружен. Файл настроек: " + _iniPath);
        }

        static void PatchSafe(Harmony h, Type t)
        {
            try { h.CreateClassProcessor(t).Patch(); }
            catch (Exception e) { Log.LogError("Не удалось применить " + t.Name + ": " + e.Message); }
        }

        void Update() { Tick(); }

        // Вызывается и из Update плагина, и из Update игрока (на случай, если объект плагина отключён игрой).
        internal static void Tick()
        {
            float now = Time.realtimeSinceStartup;
            if (now < _nextCheck) return;
            _nextCheck = now + 0.5f;
            ReloadIfChanged(force: false);
            if (_weightDirty) { _weightDirty = false; Weight.Refresh(); }
        }

        static void ReloadIfChanged(bool force)
        {
            try
            {
                if (!File.Exists(_iniPath)) return;
                var stamp = File.GetLastWriteTimeUtc(_iniPath);
                if (!force && stamp == _iniStamp) return;
                _iniStamp = stamp;
                bool oxy = false, w = false, ammo = false;
                foreach (var raw in File.ReadAllLines(_iniPath))
                {
                    var line = raw.Trim();
                    int eq = line.IndexOf('=');
                    if (eq <= 0 || line.StartsWith("#") || line.StartsWith(";")) continue;
                    var key = line.Substring(0, eq).Trim().ToLowerInvariant();
                    var val = line.Substring(eq + 1).Trim().ToLowerInvariant();
                    bool on = val == "1" || val == "true" || val == "on" || val == "yes";
                    if (key == "infinite_oxygen") oxy = on;
                    else if (key == "no_weight") w = on;
                    else if (key == "infinite_ammo") ammo = on;
                }
                if (oxy != InfiniteOxygen || force) Log.LogInfo("Бесконечный кислород: " + (oxy ? "ВКЛ" : "выкл"));
                if (w != NoWeight || force) Log.LogInfo("Без перегруза: " + (w ? "ВКЛ" : "выкл"));
                if (ammo != InfiniteAmmo || force) Log.LogInfo("Бесконечные патроны: " + (ammo ? "ВКЛ" : "выкл"));
                if (w != NoWeight) _weightDirty = true;
                InfiniteAmmo = ammo;
                InfiniteOxygen = oxy;
                NoWeight = w;
            }
            catch (Exception e) { Log.LogWarning("Ошибка чтения настроек: " + e.Message); }
        }
    }

    // ---------- Кислород ----------

    // Перед каждым "вдохом" игра один раз списывает кислород, если m_IsSetOxygen == false.
    // Ставим флаг заранее — списания не происходит, остальной цикл (пузырьки и т.д.) работает как обычно.
    [HarmonyPatch]
    static class Patch_BreathUpdate
    {
        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("PlayerBreathHandler"), "BreathUpdate");
        static void Prefix(ref bool ___m_IsSetOxygen)
        {
            if (Plugin.InfiniteOxygen) ___m_IsSetOxygen = true;
        }
    }

    // Каждый кадр: проверяем файл настроек и, если включено, держим кислород полным (после ударов).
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
        // Применить изменение сразу, не дожидаясь следующего подбора предмета.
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
            catch (Exception) { /* не в погружении — ничего страшного */ }
        }
    }

    // Можно поднимать предметы при любом весе.
    [HarmonyPatch]
    static class Patch_CheckOverloaded
    {
        static MethodBase TargetMethod() => AccessTools.Method(AccessTools.TypeByName("LootBox"), "CheckOverloadedState");
        static void Postfix(ref bool __result)
        {
            if (Plugin.NoWeight) __result = false;
        }
    }

    // Нет замедления/штрафа за перегруз: игра считает, что вес = 0.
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

    // Выстрел из ружья у игрока не тратит патрон; заодно магазин доливается до максимума.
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
                if (!(bool)_isPlayer.Invoke(__instance, null)) return true; // враги тратят как обычно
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
}
