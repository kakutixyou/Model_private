from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class UnityTemplateSpec:
    template_id: str
    title: str
    genre: str
    description: str
    keywords: list[str]
    default_project_name: str
    features: list[str] = field(default_factory=list)


TEMPLATES: dict[str, UnityTemplateSpec] = {
    "shooter_vertical": UnityTemplateSpec(
        template_id="shooter_vertical",
        title="縦シューティング（弾幕・スクロール型）",
        genre="shooter",
        description="上下左右移動・自動/手動連射・弾Prefab・敵ウェーブ生成・スコア管理＋Editor自動化スクリプト一式",
        keywords=["縦シューティング", "シューティング", "STG", "弾幕", "vertical shooter", "Unity"],
        default_project_name="VerticalShooterKit",
        features=["2D/3D対応移動", "連射クールダウン", "敵スポナー", "AutoPrefabGenerator連携"],
    ),
    "shooter_horizontal": UnityTemplateSpec(
        template_id="shooter_horizontal",
        title="横シューティング（横スクロール型）",
        genre="shooter",
        description="横スクロール移動・右方向ショット・敵ウェーブ生成・スコア管理＋Editor自動化スクリプト一式",
        keywords=["横シューティング", "横スクロール", "シューティング", "STG", "horizontal shooter", "Unity"],
        default_project_name="HorizontalShooterKit",
        features=["横スクロール移動", "右方向連射", "敵ウェーブ生成", "AutoPrefabGenerator連携"],
    ),
    "kart_racer": UnityTemplateSpec(
        template_id="kart_racer",
        title="マリオカート風レース（ドリフト・ブースト・アイテムBOX）",
        genre="racing",
        description="アーケード挙動カート制御・ドリフト＆ミニターボ・チェックポイント周回管理・アイテムボックス接触イベント＋Editor自動化一式",
        keywords=["マリオカート", "レース", "カート", "ドリフト", "ブースト", "kart", "racing", "Unity"],
        default_project_name="KartRacerKit",
        features=["ドリフト＆ブースト", "周回チェックポイント", "アイテムボックスPrefab接触", "AutoPrefabGenerator連携"],
    ),
    "slowlife_village": UnityTemplateSpec(
        template_id="slowlife_village",
        title="どうぶつの森風スローライフ（接触・クリック・ボタン押下イベント対応）",
        genre="slowlife",
        description="のんびり探索移動に加え、Prefabへの「触れる（Trigger）」「クリック（Raycast/OnMouseDown）」「近づいてボタンを押す（E/Space）」の3種イベント発火＋会話/アイテム/カスタムUnityEventに対応",
        keywords=["どうぶつの森", "動物の森", "スローライフ", "イベント", "クリック", "ボタン", "接触", "interact", "Unity"],
        default_project_name="SlowLifeVillageKit",
        features=["触れる(OnTriggerEnter)発火", "クリック(Raycast/Mouse)発火", "ボタン押下(E/Space)発火", "UnityEvent連携＆AutoPrefabGenerator"],
    ),
}


def sanitize_cs_identifier(name: str, fallback: str = "ToGameKit") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "", (name or "").strip())
    if not cleaned:
        return fallback
    if cleaned[0].isdigit():
        cleaned = f"To_{cleaned}"
    return cleaned


def _build_auto_prefab_generator_cs(namespace: str, template_id: str) -> str:
    preset_script_hint = {
        "shooter_vertical": "ToShooterEnemy",
        "shooter_horizontal": "ToShooterEnemy",
        "kart_racer": "ToItemBoxTrigger",
        "slowlife_village": "ToInteractablePrefab",
    }.get(template_id, "ToInteractablePrefab")

    return f'''#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace {namespace}.EditorTools
{{
    /// <summary>
    /// 選択中のアセット（モデル・スプライト・GameObject）から一括でPrefabを生成し、
    /// Collider / Rigidbody / Trigger / ジャンル別スクリプトを自動アタッチするEditor拡張。
    /// 配置先: Assets/Editor/ToAutoPrefabGenerator.cs
    /// </summary>
    public class ToAutoPrefabGenerator : EditorWindow
    {{
        private string outputFolder = "Assets/Prefabs/Generated";
        private bool addBoxCollider = true;
        private bool setTrigger = false;
        private bool addRigidbody = false;
        private bool useGravity = true;
        private string customComponentName = "{preset_script_hint}";
        private string tagName = "Untagged";

        [MenuItem("Tools/To/Auto Prefab Generator")]
        public static void ShowWindow()
        {{
            var win = GetWindow<ToAutoPrefabGenerator>("To Auto Prefab Generator");
            win.minSize = new Vector2(360, 300);
        }}

        private void OnGUI()
        {{
            GUILayout.Label("To Unity Prefab 自動生成ツール", EditorStyles.boldLabel);
            EditorGUILayout.HelpBox(
                "ProjectビューまたはHierarchyで対象を複数選択し、「選択アセットを一括Prefab化」を押してください。",
                MessageType.Info
            );

            outputFolder = EditorGUILayout.TextField("出力先フォルダー", outputFolder);
            addBoxCollider = EditorGUILayout.Toggle("BoxCollider を追加", addBoxCollider);
            using (new EditorGUI.DisabledScope(!addBoxCollider))
            {{
                setTrigger = EditorGUILayout.Toggle("IsTrigger を有効化（接触イベント用）", setTrigger);
            }}
            addRigidbody = EditorGUILayout.Toggle("Rigidbody を追加", addRigidbody);
            using (new EditorGUI.DisabledScope(!addRigidbody))
            {{
                useGravity = EditorGUILayout.Toggle("Use Gravity", useGravity);
            }}
            customComponentName = EditorGUILayout.TextField("自動アタッチするスクリプト名", customComponentName);
            tagName = EditorGUILayout.TagField("Tag 設定", tagName);

            GUILayout.Space(12);
            if (GUILayout.Button("選択アセットを一括Prefab化", GUILayout.Height(36)))
            {{
                GeneratePrefabsFromSelection();
            }}
        }}

        private void GeneratePrefabsFromSelection()
        {{
            var targets = Selection.objects;
            if (targets == null || targets.Length == 0)
            {{
                EditorUtility.DisplayDialog("To Auto Prefab Generator", "対象が選択されていません。", "OK");
                return;
            }}

            EnsureFolderExists(outputFolder);
            Type componentType = ResolveComponentType(customComponentName);
            int createdCount = 0;

            foreach (var obj in targets)
            {{
                GameObject instance = null;
                if (obj is GameObject go)
                {{
                    instance = (GameObject)PrefabUtility.InstantiatePrefab(go);
                    if (instance == null)
                    {{
                        instance = Instantiate(go);
                    }}
                    instance.name = go.name;
                }}
                else if (obj is Sprite sprite)
                {{
                    instance = new GameObject(sprite.name);
                    var sr = instance.AddComponent<SpriteRenderer>();
                    sr.sprite = sprite;
                }}
                else
                {{
                    continue;
                }}

                try
                {{
                    instance.tag = tagName;

                    if (addBoxCollider && instance.GetComponent<Collider>() == null)
                    {{
                        var col = instance.AddComponent<BoxCollider>();
                        col.isTrigger = setTrigger;
                    }}
                    else if (addBoxCollider && instance.GetComponent<Collider>() != null)
                    {{
                        instance.GetComponent<Collider>().isTrigger = setTrigger;
                    }}

                    if (addRigidbody && instance.GetComponent<Rigidbody>() == null)
                    {{
                        var rb = instance.AddComponent<Rigidbody>();
                        rb.useGravity = useGravity;
                    }}

                    if (componentType != null && instance.GetComponent(componentType) == null)
                    {{
                        instance.AddComponent(componentType);
                    }}

                    string prefabPath = AssetDatabase.GenerateUniqueAssetPath(
                        Path.Combine(outputFolder, instance.name + ".prefab").Replace("\\\\", "/")
                    );
                    PrefabUtility.SaveAsPrefabAsset(instance, prefabPath);
                    createdCount++;
                }}
                finally
                {{
                    DestroyImmediate(instance);
                }}
            }}

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"[ToAutoPrefabGenerator] {{createdCount}} 件のPrefabを {{outputFolder}} に生成しました。");
        }}

        private static Type ResolveComponentType(string typeName)
        {{
            if (string.IsNullOrWhiteSpace(typeName)) return null;
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {{
                foreach (var t in asm.GetTypes())
                {{
                    if ((t.Name == typeName || t.FullName == typeName) && typeof(Component).IsAssignableFrom(t))
                    {{
                        return t;
                    }}
                }}
            }}
            Debug.LogWarning($"[ToAutoPrefabGenerator] スクリプト '{{typeName}}' が見つかりませんでした（未アタッチで続行）。");
            return null;
        }}

        private static void EnsureFolderExists(string folderPath)
        {{
            string normalized = folderPath.Replace("\\\\", "/").TrimEnd('/');
            if (AssetDatabase.IsValidFolder(normalized)) return;

            string[] parts = normalized.Split('/');
            string current = parts[0];
            for (int i = 1; i < parts.Length; i++)
            {{
                string next = current + "/" + parts[i];
                if (!AssetDatabase.IsValidFolder(next))
                {{
                    AssetDatabase.CreateFolder(current, parts[i]);
                }}
                current = next;
            }}
        }}
    }}
}}
#endif
'''


def _build_shooter_files(namespace: str, orientation: str) -> list[dict[str, str]]:
    is_vertical = orientation == "vertical"
    fire_dir = "Vector3.up" if is_vertical else "Vector3.right"
    enemy_dir = "Vector3.down" if is_vertical else "Vector3.left"
    spawn_axis_comment = "画面上端からランダムXで出現" if is_vertical else "画面右端からランダムYで出現"
    spawn_pos_expr = (
        "new Vector3(Random.Range(-spawnRange, spawnRange), spawnDistance, 0f)"
        if is_vertical
        else "new Vector3(spawnDistance, Random.Range(-spawnRange, spawnRange), 0f)"
    )
    menu_label = "Vertical Shooter" if is_vertical else "Horizontal Shooter"

    player_cs = f'''using UnityEngine;

namespace {namespace}.Shooter
{{
    /// <summary>
    /// {"縦" if is_vertical else "横"}シューティング用プレイヤーコントローラー。
    /// WASD / 矢印キーで移動し、Space または左クリックで弾Prefabを発射します。
    /// </summary>
    public class ToShooterPlayer : MonoBehaviour
    {{
        [Header("移動設定")]
        [SerializeField] private float moveSpeed = 8f;
        [SerializeField] private Vector2 clampMin = new Vector2(-8f, -4.5f);
        [SerializeField] private Vector2 clampMax = new Vector2(8f, 4.5f);

        [Header("ショット設定")]
        [SerializeField] private GameObject bulletPrefab;
        [SerializeField] private Transform firePoint;
        [SerializeField] private float fireInterval = 0.16f;
        [SerializeField] private bool autoFire = false;

        private float fireTimer;

        private void Update()
        {{
            HandleMovement();
            HandleFire();
        }}

        private void HandleMovement()
        {{
            float h = Input.GetAxisRaw("Horizontal");
            float v = Input.GetAxisRaw("Vertical");
            Vector3 next = transform.position + new Vector3(h, v, 0f).normalized * (moveSpeed * Time.deltaTime);
            next.x = Mathf.Clamp(next.x, clampMin.x, clampMax.x);
            next.y = Mathf.Clamp(next.y, clampMin.y, clampMax.y);
            transform.position = next;
        }}

        private void HandleFire()
        {{
            fireTimer -= Time.deltaTime;
            bool trigger = autoFire || Input.GetKey(KeyCode.Space) || Input.GetMouseButton(0);
            if (!trigger || fireTimer > 0f || bulletPrefab == null) return;

            Vector3 spawnPos = firePoint != null ? firePoint.position : transform.position;
            Instantiate(bulletPrefab, spawnPos, Quaternion.identity);
            fireTimer = fireInterval;
        }}
    }}
}}
'''

    bullet_cs = f'''using UnityEngine;

namespace {namespace}.Shooter
{{
    /// <summary>プレイヤーの弾Prefab用スクリプト（{fire_dir}方向へ直進）。</summary>
    public class ToShooterBullet : MonoBehaviour
    {{
        [SerializeField] private float speed = 18f;
        [SerializeField] private float lifeTime = 2.5f;
        [SerializeField] private int damage = 1;

        private void Start()
        {{
            Destroy(gameObject, lifeTime);
        }}

        private void Update()
        {{
            transform.Translate({fire_dir} * (speed * Time.deltaTime), Space.World);
        }}

        private void OnTriggerEnter(Collider other)
        {{
            if (other.TryGetComponent<ToShooterEnemy>(out var enemy))
            {{
                enemy.TakeDamage(damage);
                Destroy(gameObject);
            }}
        }}
    }}
}}
'''

    enemy_cs = f'''using UnityEngine;
using UnityEngine.Events;

namespace {namespace}.Shooter
{{
    /// <summary>敵Prefab用スクリプト（{enemy_dir}方向へ進行し、被弾で撃破イベントを発火）。</summary>
    public class ToShooterEnemy : MonoBehaviour
    {{
        [SerializeField] private float speed = 3.5f;
        [SerializeField] private int maxHp = 2;
        [SerializeField] private int scoreValue = 100;
        [SerializeField] private float lifeTime = 12f;
        public UnityEvent onDefeated;

        private int currentHp;

        private void Awake()
        {{
            currentHp = maxHp;
        }}

        private void Start()
        {{
            Destroy(gameObject, lifeTime);
        }}

        private void Update()
        {{
            transform.Translate({enemy_dir} * (speed * Time.deltaTime), Space.World);
        }}

        public void TakeDamage(int amount)
        {{
            currentHp -= amount;
            if (currentHp <= 0)
            {{
                onDefeated?.Invoke();
                Debug.Log($"[Shooter] 敵を撃破！ +{{scoreValue}} pts");
                Destroy(gameObject);
            }}
        }}
    }}
}}
'''

    spawner_cs = f'''using UnityEngine;

namespace {namespace}.Shooter
{{
    /// <summary>敵Prefabを一定間隔で生成するスポナー（{spawn_axis_comment}）。</summary>
    public class ToShooterEnemySpawner : MonoBehaviour
    {{
        [SerializeField] private GameObject enemyPrefab;
        [SerializeField] private float spawnInterval = 1.2f;
        [SerializeField] private float spawnDistance = 7.5f;
        [SerializeField] private float spawnRange = 4.0f;

        private float timer;

        private void Update()
        {{
            if (enemyPrefab == null) return;
            timer += Time.deltaTime;
            if (timer >= spawnInterval)
            {{
                timer = 0f;
                Vector3 pos = {spawn_pos_expr};
                Instantiate(enemyPrefab, pos, Quaternion.identity);
            }}
        }}
    }}
}}
'''

    editor_setup_cs = f'''#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using {namespace}.Shooter;

namespace {namespace}.EditorTools
{{
    /// <summary>メニュー1クリックでシューティングの基本Prefabとシーン配置を自動生成するEditor拡張。</summary>
    public static class ToShooterQuickSetup
    {{
        [MenuItem("Tools/To/Quick Setup {menu_label}")]
        public static void QuickSetup()
        {{
            const string prefabDir = "Assets/Prefabs/Shooter";
            if (!AssetDatabase.IsValidFolder("Assets/Prefabs"))
                AssetDatabase.CreateFolder("Assets", "Prefabs");
            if (!AssetDatabase.IsValidFolder(prefabDir))
                AssetDatabase.CreateFolder("Assets/Prefabs", "Shooter");

            var bulletObj = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            bulletObj.name = "ToBullet";
            bulletObj.transform.localScale = Vector3.one * 0.35f;
            bulletObj.GetComponent<Collider>().isTrigger = true;
            bulletObj.AddComponent<ToShooterBullet>();
            var bulletPrefab = PrefabUtility.SaveAsPrefabAsset(bulletObj, prefabDir + "/ToBullet.prefab");
            Object.DestroyImmediate(bulletObj);

            var enemyObj = GameObject.CreatePrimitive(PrimitiveType.Cube);
            enemyObj.name = "ToEnemy";
            enemyObj.GetComponent<Collider>().isTrigger = true;
            var rb = enemyObj.AddComponent<Rigidbody>();
            rb.useGravity = false;
            rb.isKinematic = true;
            enemyObj.AddComponent<ToShooterEnemy>();
            var enemyPrefab = PrefabUtility.SaveAsPrefabAsset(enemyObj, prefabDir + "/ToEnemy.prefab");
            Object.DestroyImmediate(enemyObj);

            var player = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            player.name = "ToShooterPlayer";
            player.transform.position = Vector3.zero;
            var playerComp = player.AddComponent<ToShooterPlayer>();
            var playerSo = new SerializedObject(playerComp);
            playerSo.FindProperty("bulletPrefab").objectReferenceValue = bulletPrefab;
            playerSo.ApplyModifiedPropertiesWithoutUndo();

            var spawner = new GameObject("ToEnemySpawner");
            var spawnerComp = spawner.AddComponent<ToShooterEnemySpawner>();
            var spawnerSo = new SerializedObject(spawnerComp);
            spawnerSo.FindProperty("enemyPrefab").objectReferenceValue = enemyPrefab;
            spawnerSo.ApplyModifiedPropertiesWithoutUndo();

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[ToShooterQuickSetup] {menu_label} の基本Prefabとシーン配置を完了しました！");
        }}
    }}
}}
#endif
'''

    return [
        {"path": "Assets/Scripts/Shooter/ToShooterPlayer.cs", "content": player_cs},
        {"path": "Assets/Scripts/Shooter/ToShooterBullet.cs", "content": bullet_cs},
        {"path": "Assets/Scripts/Shooter/ToShooterEnemy.cs", "content": enemy_cs},
        {"path": "Assets/Scripts/Shooter/ToShooterEnemySpawner.cs", "content": spawner_cs},
        {"path": "Assets/Editor/ToShooterQuickSetup.cs", "content": editor_setup_cs},
    ]


def _build_kart_files(namespace: str) -> list[dict[str, str]]:
    kart_cs = f'''using UnityEngine;

namespace {namespace}.Racing
{{
    /// <summary>
    /// マリオカート風のアーケード挙動カートコントローラー。
    /// W/S(上下): アクセル・バック / A/D(左右): ハンドル / Shift: ドリフト＆ミニターボ。
    /// </summary>
    [RequireComponent(typeof(Rigidbody))]
    public class ToKartController : MonoBehaviour
    {{
        [Header("走行パラメータ")]
        [SerializeField] private float maxSpeed = 28f;
        [SerializeField] private float acceleration = 22f;
        [SerializeField] private float turnSpeed = 110f;

        [Header("ドリフト＆ブースト")]
        [SerializeField] private float driftTurnMultiplier = 1.45f;
        [SerializeField] private float driftChargeThreshold = 1.0f;
        [SerializeField] private float boostSpeedBonus = 12f;
        [SerializeField] private float boostDuration = 1.5f;

        private Rigidbody rb;
        private float currentSpeed;
        private float driftChargeTime;
        private float boostTimer;
        private bool isDrifting;

        private void Awake()
        {{
            rb = GetComponent<Rigidbody>();
            rb.constraints = RigidbodyConstraints.FreezeRotationX | RigidbodyConstraints.FreezeRotationZ;
        }}

        private void Update()
        {{
            if (boostTimer > 0f) boostTimer -= Time.deltaTime;

            bool driftHeld = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift);
            if (driftHeld && Mathf.Abs(currentSpeed) > 6f)
            {{
                isDrifting = true;
                driftChargeTime += Time.deltaTime;
            }}
            else if (isDrifting)
            {{
                if (driftChargeTime >= driftChargeThreshold)
                {{
                    TriggerBoost(boostDuration);
                }}
                isDrifting = false;
                driftChargeTime = 0f;
            }}
        }}

        private void FixedUpdate()
        {{
            float accelInput = Input.GetAxis("Vertical");
            float steerInput = Input.GetAxis("Horizontal");

            float targetMax = maxSpeed + (boostTimer > 0f ? boostSpeedBonus : 0f);
            currentSpeed = Mathf.MoveTowards(currentSpeed, accelInput * targetMax, acceleration * Time.fixedDeltaTime);

            float steerFactor = isDrifting ? driftTurnMultiplier : 1f;
            float turnDelta = steerInput * turnSpeed * steerFactor * Time.fixedDeltaTime * (currentSpeed >= 0f ? 1f : -1f);
            if (Mathf.Abs(currentSpeed) > 0.5f)
            {{
                rb.MoveRotation(rb.rotation * Quaternion.Euler(0f, turnDelta, 0f));
            }}

            Vector3 velocity = transform.forward * currentSpeed;
            velocity.y = rb.velocity.y;
            rb.velocity = velocity;
        }}

        public void TriggerBoost(float duration)
        {{
            boostTimer = Mathf.Max(boostTimer, duration);
            Debug.Log($"[Kart] ブースト発動！ ({{duration:F1}}秒)");
        }}
    }}
}}
'''

    item_box_cs = f'''using System.Collections;
using UnityEngine;
using UnityEngine.Events;

namespace {namespace}.Racing
{{
    /// <summary>
    /// アイテムボックスPrefab。カートが触れるとブースト等のアイテム効果を発動し、一定時間後に復活します。
    /// </summary>
    public class ToItemBoxTrigger : MonoBehaviour
    {{
        [SerializeField] private float rotateSpeed = 90f;
        [SerializeField] private float respawnDelay = 4f;
        [SerializeField] private float grantBoostDuration = 2.0f;
        public UnityEvent onItemCollected;

        private Collider col;
        private Renderer rend;

        private void Awake()
        {{
            col = GetComponent<Collider>();
            rend = GetComponentInChildren<Renderer>();
        }}

        private void Update()
        {{
            transform.Rotate(Vector3.up, rotateSpeed * Time.deltaTime, Space.World);
        }}

        private void OnTriggerEnter(Collider other)
        {{
            if (other.TryGetComponent<ToKartController>(out var kart))
            {{
                kart.TriggerBoost(grantBoostDuration);
                onItemCollected?.Invoke();
                StartCoroutine(RespawnRoutine());
            }}
        }}

        private IEnumerator RespawnRoutine()
        {{
            if (col != null) col.enabled = false;
            if (rend != null) rend.enabled = false;
            yield return new WaitForSeconds(respawnDelay);
            if (col != null) col.enabled = true;
            if (rend != null) rend.enabled = true;
        }}
    }}
}}
'''

    lap_cs = f'''using UnityEngine;
using UnityEngine.Events;

namespace {namespace}.Racing
{{
    /// <summary>周回チェックポイント＆ゴール判定。</summary>
    public class ToRaceCheckpoint : MonoBehaviour
    {{
        [SerializeField] private int checkpointIndex = 0;
        [SerializeField] private bool isFinishLine = false;
        [SerializeField] private int totalCheckpoints = 3;
        [SerializeField] private int totalLaps = 3;
        public UnityEvent<int> onLapCompleted;
        public UnityEvent onRaceFinished;

        private static int currentCheckpoint = -1;
        private static int currentLap = 1;

        private void OnTriggerEnter(Collider other)
        {{
            if (!other.GetComponent<ToKartController>()) return;

            if (isFinishLine && currentCheckpoint >= totalCheckpoints - 1)
            {{
                currentCheckpoint = -1;
                currentLap++;
                onLapCompleted?.Invoke(currentLap);
                Debug.Log($"[Kart] LAP {{currentLap}} / {{totalLaps}}");
                if (currentLap > totalLaps)
                {{
                    onRaceFinished?.Invoke();
                    Debug.Log("[Kart] ゴール！");
                }}
            }}
            else if (checkpointIndex == currentCheckpoint + 1)
            {{
                currentCheckpoint = checkpointIndex;
                Debug.Log($"[Kart] チェックポイント {{checkpointIndex}} 通過");
            }}
        }}
    }}
}}
'''

    editor_setup_cs = f'''#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using {namespace}.Racing;

namespace {namespace}.EditorTools
{{
    /// <summary>メニュー1クリックでカート本体・地面・アイテムボックスPrefabを自動生成するEditor拡張。</summary>
    public static class ToKartQuickSetup
    {{
        [MenuItem("Tools/To/Quick Setup Kart Racer")]
        public static void QuickSetup()
        {{
            const string prefabDir = "Assets/Prefabs/Racing";
            if (!AssetDatabase.IsValidFolder("Assets/Prefabs"))
                AssetDatabase.CreateFolder("Assets", "Prefabs");
            if (!AssetDatabase.IsValidFolder(prefabDir))
                AssetDatabase.CreateFolder("Assets/Prefabs", "Racing");

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "ToRaceTrackGround";
            ground.transform.localScale = new Vector3(12f, 1f, 12f);

            var kart = GameObject.CreatePrimitive(PrimitiveType.Cube);
            kart.name = "ToKartPlayer";
            kart.transform.position = new Vector3(0f, 0.6f, 0f);
            kart.transform.localScale = new Vector3(1.4f, 0.8f, 2.2f);
            kart.AddComponent<ToKartController>();

            var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = "ToItemBox";
            box.transform.position = new Vector3(0f, 1.0f, 12f);
            box.GetComponent<Collider>().isTrigger = true;
            box.AddComponent<ToItemBoxTrigger>();
            PrefabUtility.SaveAsPrefabAsset(box, prefabDir + "/ToItemBox.prefab");

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[ToKartQuickSetup] カート・床・アイテムボックスPrefabを自動セットアップしました！");
        }}
    }}
}}
#endif
'''

    return [
        {"path": "Assets/Scripts/Racing/ToKartController.cs", "content": kart_cs},
        {"path": "Assets/Scripts/Racing/ToItemBoxTrigger.cs", "content": item_box_cs},
        {"path": "Assets/Scripts/Racing/ToRaceCheckpoint.cs", "content": lap_cs},
        {"path": "Assets/Editor/ToKartQuickSetup.cs", "content": editor_setup_cs},
    ]


def _build_slowlife_files(namespace: str) -> list[dict[str, str]]:
    player_cs = f'''using UnityEngine;

namespace {namespace}.SlowLife
{{
    /// <summary>
    /// どうぶつの森風スローライフ探索プレイヤー。
    /// ・WASD / 矢印キーで移動
    /// ・左クリックで画面上の Prefab をクリック発火（Raycast）
    /// ・近づいて E / Space キーを押すと範囲内の Prefab イベントを発火
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class ToSlowLifePlayer : MonoBehaviour
    {{
        [Header("移動設定")]
        [SerializeField] private float moveSpeed = 5.5f;
        [SerializeField] private float rotateSpeed = 12f;

        [Header("インタラクト設定")]
        [SerializeField] private KeyCode interactKey = KeyCode.E;
        [SerializeField] private KeyCode altInteractKey = KeyCode.Space;
        [SerializeField] private float clickRayDistance = 100f;
        [SerializeField] private LayerMask interactableLayers = ~0;

        private CharacterController controller;
        private ToInteractablePrefab focusedTarget;

        private void Awake()
        {{
            controller = GetComponent<CharacterController>();
        }}

        private void Update()
        {{
            HandleMovement();
            HandleButtonInteract();
            HandleMouseClickInteract();
        }}

        private void HandleMovement()
        {{
            float h = Input.GetAxisRaw("Horizontal");
            float v = Input.GetAxisRaw("Vertical");
            Vector3 dir = new Vector3(h, 0f, v).normalized;

            if (dir.sqrMagnitude > 0.01f)
            {{
                Quaternion targetRot = Quaternion.LookRotation(dir, Vector3.up);
                transform.rotation = Quaternion.Slerp(transform.rotation, targetRot, rotateSpeed * Time.deltaTime);
                controller.SimpleMove(dir * moveSpeed);
            }}
            else
            {{
                controller.SimpleMove(Vector3.zero);
            }}
        }}

        private void HandleButtonInteract()
        {{
            if (focusedTarget == null) return;
            if (Input.GetKeyDown(interactKey) || Input.GetKeyDown(altInteractKey))
            {{
                focusedTarget.TriggerByButton(gameObject);
            }}
        }}

        private void HandleMouseClickInteract()
        {{
            if (!Input.GetMouseButtonDown(0)) return;
            Camera cam = Camera.main;
            if (cam == null) return;

            Ray ray = cam.ScreenPointToRay(Input.mousePosition);
            if (Physics.Raycast(ray, out RaycastHit hit, clickRayDistance, interactableLayers))
            {{
                var interactable = hit.collider.GetComponentInParent<ToInteractablePrefab>();
                if (interactable != null)
                {{
                    interactable.TriggerByClick(gameObject);
                }}
            }}
        }}

        public void SetFocusedInteractable(ToInteractablePrefab target)
        {{
            focusedTarget = target;
        }}

        public void ClearFocusedInteractable(ToInteractablePrefab target)
        {{
            if (focusedTarget == target)
            {{
                focusedTarget = null;
            }}
        }}
    }}
}}
'''

    interactable_cs = f'''using UnityEngine;
using UnityEngine.Events;

namespace {namespace}.SlowLife
{{
    /// <summary>
    /// どうぶつの森風イベント対応Prefabコンポーネント。
    /// 1) 触れる（OnTriggerEnter / OnCollisionEnter）
    /// 2) クリックする（OnMouseDown / プレイヤーRaycast）
    /// 3) 近づいてボタンを押す（E / Space キー）
    /// の3種類のトリガーをInspectorから自由にON/OFFし、UnityEventで会話・アイテム・扉移動などを発火できます。
    /// </summary>
    public class ToInteractablePrefab : MonoBehaviour
    {{
        [Header("イベント基本情報")]
        [SerializeField] private string eventTitle = "ふしぎなオブジェクト";
        [TextArea(2, 4)]
        [SerializeField] private string dialogueMessage = "こんにちは！ここを調べるとイベントが起きます。";
        [SerializeField] private string rewardItemName = "";
        [SerializeField] private bool oneShot = false;

        [Header("発火条件（複数同時ON可能）")]
        [SerializeField] private bool triggerOnTouch = true;
        [SerializeField] private bool triggerOnClick = true;
        [SerializeField] private bool triggerOnButtonPress = true;

        [Header("発火時イベント（Inspectorから任意の処理を追加可能）")]
        public UnityEvent<string> onEventTriggered;
        public UnityEvent onTouchEvent;
        public UnityEvent onClickEvent;
        public UnityEvent onButtonPressEvent;

        private bool hasTriggered = false;
        private bool playerInRange = false;

        private void OnTriggerEnter(Collider other)
        {{
            if (!other.TryGetComponent<ToSlowLifePlayer>(out var player)) return;

            playerInRange = true;
            if (triggerOnButtonPress)
            {{
                player.SetFocusedInteractable(this);
                Debug.Log($"[SlowLife] 「{{eventTitle}}」に接近（E / Space で調べる）");
            }}

            if (triggerOnTouch)
            {{
                ExecuteEvent("Touch", onTouchEvent);
            }}
        }}

        private void OnTriggerExit(Collider other)
        {{
            if (!other.TryGetComponent<ToSlowLifePlayer>(out var player)) return;
            playerInRange = false;
            player.ClearFocusedInteractable(this);
        }}

        private void OnCollisionEnter(Collision collision)
        {{
            if (!triggerOnTouch) return;
            if (collision.gameObject.GetComponent<ToSlowLifePlayer>() != null)
            {{
                ExecuteEvent("Touch", onTouchEvent);
            }}
        }}

        private void OnMouseDown()
        {{
            if (!triggerOnClick) return;
            ExecuteEvent("Click", onClickEvent);
        }}

        public void TriggerByClick(GameObject actor)
        {{
            if (!triggerOnClick) return;
            ExecuteEvent("Click", onClickEvent);
        }}

        public void TriggerByButton(GameObject actor)
        {{
            if (!triggerOnButtonPress || !playerInRange) return;
            ExecuteEvent("ButtonPress", onButtonPressEvent);
        }}

        private void ExecuteEvent(string triggerKind, UnityEvent specificEvent)
        {{
            if (oneShot && hasTriggered) return;
            hasTriggered = true;

            string logText = $"[SlowLife Event:{{triggerKind}}] {{eventTitle}}: {{dialogueMessage}}";
            if (!string.IsNullOrEmpty(rewardItemName))
            {{
                logText += $" （アイテム入手: {{rewardItemName}}）";
            }}
            Debug.Log(logText);

            specificEvent?.Invoke();
            onEventTriggered?.Invoke(dialogueMessage);
        }}
    }}
}}
'''

    editor_setup_cs = f'''#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using {namespace}.SlowLife;

namespace {namespace}.EditorTools
{{
    /// <summary>
    /// メニュー1クリックで「どうぶつの森風」の広場・プレイヤー・
    /// 3種インタラクト対応Prefab（住民・フルーツ・掲示板）を一括生成するEditor拡張。
    /// </summary>
    public static class ToSlowLifeQuickSetup
    {{
        [MenuItem("Tools/To/Quick Setup SlowLife Village")]
        public static void QuickSetup()
        {{
            const string prefabDir = "Assets/Prefabs/SlowLife";
            if (!AssetDatabase.IsValidFolder("Assets/Prefabs"))
                AssetDatabase.CreateFolder("Assets", "Prefabs");
            if (!AssetDatabase.IsValidFolder(prefabDir))
                AssetDatabase.CreateFolder("Assets/Prefabs", "SlowLife");

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "ToVillageGround";
            ground.transform.localScale = new Vector3(6f, 1f, 6f);

            var player = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            player.name = "ToSlowLifePlayer";
            player.transform.position = new Vector3(0f, 1f, 0f);
            Object.DestroyImmediate(player.GetComponent<CapsuleCollider>());
            player.AddComponent<ToSlowLifePlayer>();

            CreateEventPrefab(
                prefabDir, "ToApplePickup", PrimitiveType.Sphere, new Vector3(-3f, 0.6f, 3f),
                "リンゴ", "おいしそうなリンゴを拾った！", "リンゴ",
                touch: true, click: true, button: false, oneShot: true
            );

            CreateEventPrefab(
                prefabDir, "ToVillagerNPC", PrimitiveType.Cylinder, new Vector3(3f, 1.0f, 3f),
                "むらびと", "やあ！今日もいい天気だね。Prefabsからいろんなイベントを作れるよ！", "",
                touch: false, click: true, button: true, oneShot: false
            );

            CreateEventPrefab(
                prefabDir, "ToNoticeBoard", PrimitiveType.Cube, new Vector3(0f, 1.0f, 5f),
                "むらのお知らせ掲示板", "【お知らせ】Tools/To/Auto Prefab Generator で新しい家具や木を一括Prefab化できます。", "",
                touch: false, click: true, button: true, oneShot: false
            );

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[ToSlowLifeQuickSetup] どうぶつの森風フィールドと3種イベントPrefabを自動セットアップしました！");
        }}

        private static void CreateEventPrefab(
            string prefabDir, string objName, PrimitiveType primitive, Vector3 pos,
            string title, string message, string reward,
            bool touch, bool click, bool button, bool oneShot
        )
        {{
            var obj = GameObject.CreatePrimitive(primitive);
            obj.name = objName;
            obj.transform.position = pos;
            var col = obj.GetComponent<Collider>();
            col.isTrigger = true;

            var comp = obj.AddComponent<ToInteractablePrefab>();
            var so = new SerializedObject(comp);
            so.FindProperty("eventTitle").stringValue = title;
            so.FindProperty("dialogueMessage").stringValue = message;
            so.FindProperty("rewardItemName").stringValue = reward;
            so.FindProperty("triggerOnTouch").boolValue = touch;
            so.FindProperty("triggerOnClick").boolValue = click;
            so.FindProperty("triggerOnButtonPress").boolValue = button;
            so.FindProperty("oneShot").boolValue = oneShot;
            so.ApplyModifiedPropertiesWithoutUndo();

            PrefabUtility.SaveAsPrefabAsset(obj, prefabDir + "/" + objName + ".prefab");
        }}
    }}
}}
#endif
'''

    return [
        {"path": "Assets/Scripts/SlowLife/ToSlowLifePlayer.cs", "content": player_cs},
        {"path": "Assets/Scripts/SlowLife/ToInteractablePrefab.cs", "content": interactable_cs},
        {"path": "Assets/Editor/ToSlowLifeQuickSetup.cs", "content": editor_setup_cs},
    ]


def list_unity_templates() -> list[dict[str, Any]]:
    return [
        {
            "template_id": spec.template_id,
            "title": spec.title,
            "genre": spec.genre,
            "description": spec.description,
            "keywords": list(spec.keywords),
            "default_project_name": spec.default_project_name,
            "features": list(spec.features),
        }
        for spec in TEMPLATES.values()
    ]


def build_unity_template_bundle(
    template_id: str,
    *,
    project_name: str | None = None,
    include_auto_prefab_generator: bool = True,
) -> dict[str, Any]:
    if template_id not in TEMPLATES:
        raise ValueError(f"未対応のテンプレートIDです: {template_id} (利用可能: {', '.join(TEMPLATES)})")

    spec = TEMPLATES[template_id]
    safe_ns = sanitize_cs_identifier(project_name or spec.default_project_name, spec.default_project_name)

    files: list[dict[str, str]] = []
    if include_auto_prefab_generator:
        files.append({
            "path": "Assets/Editor/ToAutoPrefabGenerator.cs",
            "content": _build_auto_prefab_generator_cs(safe_ns, template_id),
        })

    if template_id == "shooter_vertical":
        files.extend(_build_shooter_files(safe_ns, "vertical"))
    elif template_id == "shooter_horizontal":
        files.extend(_build_shooter_files(safe_ns, "horizontal"))
    elif template_id == "kart_racer":
        files.extend(_build_kart_files(safe_ns))
    elif template_id == "slowlife_village":
        files.extend(_build_slowlife_files(safe_ns))

    return {
        "id": f"unity_template_{template_id}",
        "template_id": template_id,
        "title": spec.title,
        "category": "UnityTemplate",
        "language": "csharp",
        "framework": "Unity",
        "project_name": safe_ns,
        "description": spec.description,
        "keywords": list(spec.keywords),
        "tags": ["unity", "csharp", "editor", spec.genre, template_id],
        "features": list(spec.features),
        "blueprint_files": files,
    }
