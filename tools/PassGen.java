import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

/** 生成演示账号密码的 BCrypt 摘要（仅开发期使用） */
public class PassGen {
    public static void main(String[] args) {
        BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();
        String raw = args.length > 0 ? args[0] : "123456";
        System.out.println(encoder.encode(raw));
        System.out.println("verify=" + encoder.matches(raw, encoder.encode(raw)));
    }
}
