using UnityEngine;

namespace KartRacerKit.Racing
{
    public class ToItemBoxTrigger : MonoBehaviour
    {
        [SerializeField] private float rotateSpeed = 90f;
        [SerializeField] private float respawnDelay = 4f;
        [SerializeField] private float grantBoostDuration = 2f;
        public void Configure(float rotation, float respawn, float boostDuration)
        { rotateSpeed = Mathf.Max(0f, rotation); respawnDelay = Mathf.Max(0f, respawn); grantBoostDuration = Mathf.Max(0f, boostDuration); }
    }
}
