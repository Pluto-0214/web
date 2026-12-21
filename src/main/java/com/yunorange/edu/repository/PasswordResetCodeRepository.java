package com.yunorange.edu.repository;

import com.yunorange.edu.domain.PasswordResetCode;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface PasswordResetCodeRepository extends JpaRepository<PasswordResetCode, Long> {

    Optional<PasswordResetCode> findTopByUsernameOrderByIdDesc(String username);

    List<PasswordResetCode> findByUsername(String username);
}
