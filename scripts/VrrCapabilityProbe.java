public final class VrrCapabilityProbe {
 public static void main(String[] args) throws Exception {
  Class<?> c=Class.forName("com.samsung.android.rune.CoreRune");
  for(String n:new String[]{"FW_VRR_POLICY","FW_VRR_SEAMLESS","FW_VRR_REFRESH_RATE_MODE","FW_VRR_SYSTEM_HISTORY","FW_VRR_DISCRETE"}) System.out.println(n+"="+c.getField(n).get(null));
  Class<?> ff=Class.forName("com.samsung.android.feature.SemFloatingFeature");Object inst=ff.getMethod("getInstance").invoke(null);
  System.out.println("FLOATING_HFR_MODE="+ff.getMethod("getString",String.class).invoke(inst,"SEC_FLOATING_FEATURE_LCD_CONFIG_HFR_MODE"));
 }
}
