using UnityEngine;

namespace KartRacerKit.Racing
{
    public class ToKartController : MonoBehaviour
    {
        [SerializeField] private float maxSpeed = 28f;
        [SerializeField] private float acceleration = 22f;
        [SerializeField] private float turnSpeed = 110f;
        [SerializeField] private float driftTurnMultiplier = 1.45f;
        [SerializeField] private float driftChargeThreshold = 1f;
        [SerializeField] private float boostSpeedBonus = 12f;
        [SerializeField] private float boostDuration = 1.5f;
        public void Configure(float speed, float accel, float turn, float driftMultiplier, float driftThreshold, float boostBonus, float duration)
        {
            maxSpeed = speed; acceleration = accel; turnSpeed = turn; driftTurnMultiplier = driftMultiplier;
            driftChargeThreshold = driftThreshold; boostSpeedBonus = boostBonus; boostDuration = duration;
        }
        public void TriggerBoost(float duration) { boostDuration = Mathf.Max(0f, duration); }
    }
}
